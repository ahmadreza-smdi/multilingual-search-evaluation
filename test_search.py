"""Regression tests. Run python3 -B -m unittest -v in the project folder."""
import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

import compare
from crosscheck import check, read
from study import add_phrase, change, choose, build, csv_file
from repair import repairs

ROOT = Path(__file__).resolve().parent


class Study(unittest.TestCase):
    def test_rebuild(self):
        for name, raw in build().items():
            self.assertEqual(raw, (ROOT / "results" / name).read_bytes(), name)

    def test_recheck(self):
        with contextlib.redirect_stdout(io.StringIO()):
            found = check()
        self.assertEqual(dict(found), {("1B", "en-1-1A"): 4, ("1B", "fa-1-1A"): 4,
                                       ("5A", "fa-1-5B"): 15, ("5A", "ar-1-5B"): 15})

    def test_no_tie_within_a_page(self):
        self.assertEqual(add_phrase("A", .6, "A", .6), ("A", .6))

    def test_tied_pages(self):
        self.assertEqual(choose({"A": .8, "B": .8, "C": .7}), ("-", .8))
        self.assertEqual(add_phrase("A", .8, "B", .8), ("-", .8))

    def test_break_tie(self):
        self.assertEqual(add_phrase("-", .8, "C", .9), ("C", .9))
        self.assertEqual(add_phrase("-", .8, "C", .8), ("-", .8))

    def test_lost_to_review(self):
        self.assertEqual(change("B", "B", "-"), "lost")
        self.assertEqual(change("B", "-", "A"), "changed_miss")

    def test_repair(self):
        rows = repairs()
        self.assertEqual(csv_file(rows), (ROOT / "results" / "repairs.csv").read_bytes())
        self.assertEqual(len(rows), 133)
        self.assertEqual(sum(r["safe_on_sample"] for r in rows), 4)
        self.assertTrue(all(not r["recovered"] for r in rows if not r["counterpart"]))
        for r in (r for r in rows if r["counterpart"]):
            if r["first"] == "1B":
                self.assertEqual(r["two"] - r["one"], 3)
                self.assertEqual(r["safe_on_sample"], 1)
            else:
                self.assertEqual(r["two"] - r["one"], -1)
                self.assertEqual(r["given_up"], "ar-2-5A fa-2-5A")
                self.assertEqual(r["remaining_losses"], "fa-1-5B")

    def test_matched_totals(self):
        atm, taxi, order = read("examples.csv")
        self.assertEqual((atm["loss"], atm["fix"], atm["other"]), ("2", "6", "3"))
        self.assertEqual((taxi["loss"], order["loss"]), ("2", "0"))
        for k in ("en", "fa", "ar"):
            for side in ("_before", "_after"):
                self.assertEqual(taxi[k + side], order[k + side])

    def test_embedded_cases(self):
        raw = (ROOT / "Samadi-Search-Review.html").read_text(encoding="utf-8")
        data = json.loads(raw.split("const {words,edits,questions,titles}=")[1].split(";\nconst names=")[0])
        self.assertEqual(len(data["questions"]), 144)
        for key in ("atm", "pickup", "delivery"):
            demo = data["edits"][key]
            self.assertEqual(len(demo["rows"]), 144)
            for x, r in zip(demo["rows"], read(key + ".csv"), strict=True):
                self.assertEqual(x, {k: r[k] for k in x})
                self.assertEqual(r["question"], data["questions"][r["case"]])
                titles = data["titles"][r["language"]]
                self.assertEqual(r["first_page"], titles[r["before"]])
                self.assertEqual(r["new_page"], titles[r["after"]])


class Supplier(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.files = [Path(self.home.name) / n for n in ("manifest.csv", "before.csv", "after.csv")]
        self.inputs = ["case,language,expected\nC1,en,A\nC2,fa,B\n",
                       "case,result\nC1,A\nC2,A\n", "case,result\nC2,B\nC1,B\n"]
        for p, s in zip(self.files, self.inputs):
            p.write_text(s, encoding="utf-8")

    def test_supplied_example(self):
        r = compare.compare(*[ROOT / "sample" / p.name for p in self.files])
        self.assertEqual(r["lost_cases"], ["en-1-1A", "fa-1-1A"])
        self.assertEqual(len(r["changes"]), 11)
        self.assertEqual(r["by_language"]["ar"]["after"], 30)

    def test_join_by_id(self):
        result = compare.compare(*self.files)
        self.assertEqual(result["lost_cases"], ["C1"])
        self.assertEqual(result["by_language"]["fa"]["fixed"], 1)

    def test_unchanged(self):
        result = compare.compare(self.files[0], self.files[1], self.files[1])
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["by_language"]["fa"]["still_missed"], 1)

    def test_another_miss(self):
        self.files[2].write_text("case,result\nC1,A\nC2,Z\n", encoding="utf-8")
        self.assertEqual(compare.compare(*self.files)["by_language"]["fa"]["changed_miss"], 1)

    def test_reject_bad_exports(self):
        for i in range(3):
            s = self.inputs[i]
            for bad in ["", s.splitlines()[0] + "\n", s + s.splitlines()[1],
                        s.replace("C2", "C3"), s.replace("C2", " C2"),
                        s.replace("C1", ""), s.replace("C1", "=A1"),
                        s.replace("C1", "C1,Z"), s.replace("case,", "id,"),
                        s.split("C2")[0], s + '"unclosed']:
                with self.subTest(file=i, data=bad):
                    self.files[i].write_text(bad, encoding="utf-8")
                    with self.assertRaises((csv.Error, ValueError)):
                        compare.compare(*self.files)
            self.files[i].write_text(s, encoding="utf-8")

    def test_exit_policy(self):
        args = [str(p) for p in self.files]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(compare.main(args), 0)
            self.assertEqual(compare.main(args + ["--fail-on-loss"]), 1)
            self.assertEqual(compare.main([args[0], args[1], args[1], "--fail-on-loss"]), 0)

    def test_invalid_is_an_error(self):
        self.files[2].write_bytes(b"\xff")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            compare.main(list(map(str, self.files)))
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
