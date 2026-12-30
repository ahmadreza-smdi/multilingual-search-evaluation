import contextlib
import csv
import io
import json
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from compare_mrr import compare, main

DATA = Path(__file__).resolve().parent / "results"


def case(n):
    return [
        DATA / "answers.qrels",
        DATA / f"edit{n}-before.run",
        DATA / f"edit{n}-after.run",
    ]


class Published(unittest.TestCase):
    def test_six_improvements(self):
        with (DATA / "panels.csv").open(encoding="utf-8") as f:
            panel = [
                r
                for r in csv.DictReader(f)
                if r["edit"] == "2442" and r["language"] != "all"
            ]
        self.assertEqual(len(panel), 3)
        for r in panel:
            for field in ("hits", "sixths"):
                self.assertGreater(int(r[field + "_after"]), int(r[field + "_before"]))

    def test_main(self):
        x = compare(*case(2442))
        self.assertEqual(x["mrr"]["exact"], ["305/432", "157/216"])
        self.assertEqual(x["recall"]["exact"], ["7/8", "43/48"])
        self.assertEqual(x["lost_all"], ["q043", "q108"])
        self.assertEqual(x["gained_first"], ["q006", "q081", "q086", "q096", "q125"])
        self.assertEqual(x["lost_all"], x["lost_any"])
        self.assertEqual(len(x["changed"]), 12)

    def test_same_baseline(self):
        def strip(p):
            return [r.rsplit(" ", 1)[0] for r in p.read_text().splitlines()]

        self.assertEqual(strip(case(65)[1]), strip(case(71)[1]))

    def test_matched_totals(self):
        a, b = [compare(*case(t)) for t in (65, 71)]
        for field in ("mrr", "recall"):
            self.assertTrue(a[field]["improved"])
            self.assertEqual(a[field], b[field])
        self.assertEqual(a["lost_all"], ["q073"])
        self.assertEqual(b["lost_all"], [])
        self.assertEqual(a["gained_first"], ["q054", "q056"])
        self.assertEqual(b["gained_first"], ["q008"])

    def test_every_depth(self):
        for k in range(1, 17):
            f = compare(*case(2442), k)
            b = compare(case(2442)[0], *reversed(case(2442)[1:]), k)
            self.assertEqual(f["lost_all"], b["gained_first"])
            self.assertEqual(f["recall"]["exact"], b["recall"]["exact"][::-1])
            self.assertEqual(f["mrr"]["exact"], b["mrr"]["exact"][::-1])
        self.assertEqual(f["recall"]["exact"], ["1", "1"])


class Inputs(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.paths = [Path(t.name) / name for name in ("qrels", "old", "new")]
        self.labels = "q 0 a 1\nq 0 b 2\nq 0 c 0\n"
        self.old = "q Q0 b 2 0.6 old\nq Q0 a 1 1 old\n"
        self.new = "q Q0 d 1 1 new\nq Q0 b 2 0.6 new\n"

    def run_pair(self, q=None, a=None, b=None, k=2):
        for p, s, v in zip(
            self.paths, (q, a, b), (self.labels, self.old, self.new), strict=True
        ):
            p.write_text(v if s is None else s, encoding="utf-8")
        return compare(*self.paths, k=k)

    def test_rr_is_first_recall_is_all(self):
        f = self.run_pair()
        self.assertEqual(f["mrr"]["exact"], ["1", "1/2"])
        self.assertEqual(f["recall"]["exact"], ["1", "1/2"])
        self.assertEqual(f["lost_any"], ["q"])
        self.assertFalse(f["lost_all"])
        self.assertEqual(f["changed"][0]["removed"], ["a"])

    def test_macro_not_micro(self):
        f = self.run_pair(
            self.labels + "v 0 e 1\n",
            self.old + "v Q0 z 1 0 old\nv Q0 h 2 -1 old\n",
            self.new + "v Q0 e 1 2 new\nv Q0 h 2 -1 new\n",
        )
        self.assertEqual(f["recall"]["exact"], ["1/2", "3/4"])
        self.assertEqual(f["mrr"]["exact"], ["1/2", "3/4"])

    def test_same_rr_different_answer(self):
        f = self.run_pair(k=1, b="q Q0 b 1 .8 now\n")
        self.assertEqual(f["mrr"]["exact"], ["1", "1"])
        self.assertEqual(f["recall"]["exact"], ["1/2", "1/2"])
        self.assertTrue(f["lost_any"])
        self.assertFalse(f["lost_all"])

    def test_negative_and_zero(self):
        f = self.run_pair(
            self.labels + "q 0 d -1\n", b="q Q0 c 1 1 new\nq Q0 d 2 0 new\n"
        )
        self.assertTrue(f["lost_all"])
        self.assertEqual(f["recall"]["after"], 0)

    def test_tied_and_reversed_scores(self):
        for score in ("0.6", "0.1"):
            f = self.run_pair(a=self.old.replace("1 1 old", "1 " + score + " old"))
            self.assertEqual(f["non_decreasing_score_steps"]["before"], ["q"])
            self.assertEqual(f["mrr"]["before"], 1)

    def test_bom_spaces(self):
        f = self.run_pair(
            q="\ufeff" + self.labels.replace(" ", "\t") + "\n", b=self.old
        )
        self.assertEqual(f["changed"], [])
        self.assertEqual(Fraction(f["recall"]["exact"][0]), 1)

    def test_missing_and_invalid_labels(self):
        for q in [
            "",
            "q 0 x 0",
            "q 0 a x",
            "q 1 d 1",
            "q 0 a 1.0",
            "q 0",
            "q 0 b 1\nq 0 b 2",
            "q 0 a 1\nv 0 a 1",
            "q 0 =file 1",
        ]:
            with self.subTest(q=q), self.assertRaises(ValueError):
                self.run_pair(q=q)

    def test_invalid_runs_on_either_side(self):
        x = "q Q0 d 1 0.1 new\n"
        for r in [
            "",
            x,
            x + x,
            x + "q Q0 c 1 0 new",
            x + "q Q0 c 3 0 new",
            x + "q Q0 c 2 0 other",
            x + "q Q0 c 2 nan new",
            x + "q Q0 c 2 1e9999 new",
            x + "q Q0 c 2 inf new",
            x + "q Q0 c 0 0 new",
            x + "q XX c 2 0 new",
            x + "q Q0 c 2 0",
            x + "w Q0 c 2 0 new",
            x + "q Q0 " + "a" * 161 + " 2 0 new",
        ]:
            for arg in ("a", "b"):
                with self.subTest(run=r, arg=arg), self.assertRaises(ValueError):
                    self.run_pair(**{arg: r})

    def test_cutoff(self):
        for k in (0, -1, 1001, True, 1.5):
            with self.assertRaises(ValueError):
                self.run_pair(k=k)

    def test_exit_policy(self):
        self.run_pair()
        for policy, code in [("none", 0), ("empty", 0), ("removed", 1)]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(
                    main([*map(str, self.paths), "--k", "2", "--fail-on", policy]), code
                )
            self.assertEqual(json.loads(out.getvalue())["lost_any"], ["q"])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                main([*map(str, self.paths), "--k", "1", "--fail-on", "empty"]), 1
            )

    def test_invalid_file(self):
        self.run_pair()
        self.paths[0].write_bytes(b"\xff")
        with (
            contextlib.redirect_stderr(io.StringIO()),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(main(list(map(str, self.paths))), 2)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
