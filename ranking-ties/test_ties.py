from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import contextlib
import io
import sys
import unittest
from unittest.mock import patch

import audit
import study


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.paths = [self.folder / p for p in ("qrels", "a", "b")]
        self.lines = ["x 0 A 1\nx 0 B 0\n",
                      "x Q0 B 2 0.21 old\nx Q0 A 1 0.84 old\n",
                      "x Q0 B 1 0.841 new\nx Q0 A 2 0.839 new\n"]
        self.write()

    def write(self):
        for p, text in zip(self.paths, self.lines):
            p.write_text(text, encoding="utf-8")

    def check(self, **kw):
        self.write()
        return audit.audit(*self.paths, k=1, **kw)

    def test_loss_obscured(self):
        r = self.check()
        self.assertEqual(r["served"]["lost"], ["x"])
        self.assertTrue(r["desc"]["flag"])
        self.assertFalse(r["asc"]["flag"])
        self.assertEqual(r["after"]["tie_at_export_end"], ["x"])
        self.assertTrue(r["changed"])

    def test_original_order(self):
        self.assertFalse(self.check(places=8)["changed"])

    def test_gain(self):
        self.lines[1], self.lines[2] = self.lines[2], self.lines[1]
        r = self.check()
        self.assertEqual(r["served"]["gained"], ["x"])
        self.assertEqual(r["asc"]["gained"], [])

    def test_tied_input(self):
        self.lines[2] = self.lines[2].replace("0.839", "0.841")
        self.assertEqual(self.check()["after"]["raw_boundary_ties"], ["x"])

    def test_rerank(self):
        self.lines[2] = self.lines[2].replace("0.839", "0.9")
        self.assertEqual(self.check()["after"]["score_increases"], ["x"])

    def test_multiple_positives(self):
        self.lines[0] = "x 0 A 2\nx 0 B 1\n"
        self.assertFalse(self.check()["changed"])

    def test_absent_positive(self):
        self.lines[0] = "x 0 Z 1\nx 0 A -1\n"
        self.assertEqual(self.check()["served"]["before_hits"], 0)

    def test_half_even(self):
        group = {"A": (1, Decimal("0.245")), "B": (2, Decimal("-2.5e-2")),
                 "C": (3, Decimal(".235"))}
        ids, scores = audit.score_order(group, 2, True)
        self.assertEqual(ids, ["C", "A", "B"])
        self.assertEqual(str(scores["B"]), "-0.02")
        self.assertEqual(str(scores["A"]), "0.24")

    def test_ascii_not_natural(self):
        group = {"10": (2, Decimal("1")), "2": (1, Decimal("1"))}
        self.assertEqual(audit.score_order(group, 0, False)[0], ["10", "2"])

    def test_invalid_queries(self):
        for value in ("", "x 0 A 0", "y 0 B 1", "x 0 A 1\nx 0 A 0",
                      "x 1 A 1", "x 0 A 1.0", "x 0 A 1\ny 0 B 2", "x 0 آی 1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.lines[0] = value
                self.check()

    def test_invalid_runs(self):
        for value in ("", "x Q0 B 1 0 new", "x Q0 B 2 0 new", "x Q0 A 1 0 bad",
                      "x Q0 A 3 0 new", "x Q0 A 1 0 new", "z Q0 A 2 0 new",
                      "x Q1 A 2 0 new", "x Q0 A 2 -inf new", "x Q0 A 2 NaN new",
                      "x Q0 A 2 1e9999 new", "x Q0 A 2 1_1 new", "x Q0 A 2 0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.lines[2] = "x Q0 B 1 .841 new\n" + value
                self.check()

    def test_bad_parameters(self):
        for k, places in ((0, 3), (3, 0), (1, 13), (1, -1)):
            with self.subTest(k=k, places=places), self.assertRaises(ValueError):
                audit.audit(*self.paths, k, places)

    def test_exit_status(self):
        argv = ["audit.py", "--qrels", str(self.paths[0]), "--before", str(self.paths[1]),
                "--after", str(self.paths[2]), "--k", "1"]
        for args, code in (([], 0), (["--fail-on-change"], 1),
                           (["--fail-on-change", "--places", "8"], 0)):
            with patch.object(sys, "argv", argv + args), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(audit.main(), code)

    def test_invalid_exit(self):
        with patch.object(sys, "argv", ["audit.py"]), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                audit.main()
            self.assertEqual(exc.exception.code, 2)


class ReplayTests(unittest.TestCase):
    def test_counts(self):
        rows = study.table("summary.csv")
        self.assertEqual(len(rows), 36)
        for row in rows:
            self.assertEqual(int(row["reference_flags"]) - int(row["removed"]) +
                             int(row["added"]), int(row["export_flags"]))
            if int(row["places"]) >= 4:
                self.assertEqual(row["changed_loss_sets"], "0")

    def test_recover_primary(self):
        cases = study.table("losses.csv")
        self.assertEqual(len(cases), 2608)
        for rule, removed, added, distinct in [("asc", 43, 32, 2), ("desc", 32, 38, 3)]:
            self.assertEqual(sum(bool(r["reference"]) and not r[rule] for r in cases), removed)
            self.assertEqual(sum(bool(r[rule]) and not r["reference"] for r in cases), added)
            self.assertEqual(len(set().union(*(set(r["reference"].split()) ^
                                                set(r[rule].split()) for r in cases))), distinct)

    def test_exports(self):
        cases = study.table("losses.csv")
        with TemporaryDirectory() as tmp:
            for n in (8, 47, 50, 281, 585, 1600, 1605, 2447):
                path = Path(tmp) / str(n)
                study.export_runs(n, path)
                r = audit.audit(path/"answers.qrels", path/"before.run", path/"after.run")
                for rule, key in (("served", "reference"), ("asc", "asc"), ("desc", "desc")):
                    self.assertEqual(r[rule]["lost"], cases[n-1][key].split())

    def test_preserve_directory(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                study.export_runs(1, Path(tmp))

    def test_unknown_edit(self):
        with self.assertRaises(ValueError):
            study.export_runs(0, None)


if __name__ == "__main__":
    unittest.main()
