"""Regression checks for the three-version audit."""
from contextlib import redirect_stderr, redirect_stdout
from itertools import product
import io
import json
from pathlib import Path
import tempfile
import unittest

from compare_repair import audit, compare, main

SAMPLE = Path(__file__).resolve().parent / "sample"
PATHS = [str(SAMPLE / (name + ".csv")) for name in ("manifest", "before", "after")]


class Retention(unittest.TestCase):
    def test_all_eight_histories(self):
        for a, b, c in product((False, True), repeat=3):
            with self.subTest(a=a, b=b, c=c):
                report = audit({"q": True}, {"q": a}, {"q": b}, {"q": c})
                self.assertEqual(report["retained_previous_run"], not b or c)
                self.assertEqual(report["retained_both_runs"], c or not (a or b))
                self.assertEqual(bool(report["original_losses_recovered"]), a and not b and c)
                self.assertEqual(bool(report["original_losses_still_open"]), a and not b and not c)
                self.assertEqual(bool(report["new_gains_lost"]), b and not a and not c)
                self.assertEqual(bool(report["lost_after_two_successes"]), a and b and not c)
                self.assertEqual(bool(report["first_correct_on_candidate"]), not a and not b and c)
                self.assertEqual(report["missed_in_all_three"], int(not (a or b or c)))

    def test_dropoff(self):
        r = compare(*PATHS, SAMPLE / "dropoff.csv")
        self.assertEqual(r["correct"], [79, 83, 83])
        self.assertEqual(r["correct_in_either_prior_run"], 85)
        self.assertTrue(r["retained_previous_run"])
        self.assertFalse(r["retained_both_runs"])
        self.assertEqual(r["original_losses_still_open"], ["en-1-1A", "fa-1-1A"])

    def test_card(self):
        r = compare(*PATHS, SAMPLE / "card.csv")
        self.assertEqual(r["correct"], [79, 83, 86])
        self.assertEqual(r["original_losses_recovered"], ["en-1-1A", "fa-1-1A"])
        self.assertEqual(r["first_correct_on_candidate"], ["fa-3-1A"])
        self.assertTrue(r["retained_both_runs"])
        self.assertEqual(r["missed_in_all_three"], 58)

    def test_synthetic_repair_loses_one_new_success(self):
        # Hypothetical counterexample, separate from the model results.
        from compare import load
        cases = {k: v[1] for k, v in load(PATHS[0], ["case", "language", "expected"]).items()}
        a, b = [{k: v[0] for k, v in load(f, ["case", "result"]).items()} for f in PATHS[1:]]
        c = dict(b)
        for key in ("en-1-1A", "fa-1-1A", "ar-1-1B"):
            c[key] = a[key]
        r = audit(cases, a, b, c)
        self.assertEqual(r["correct"], [79, 83, 84])
        self.assertEqual(r["original_losses_still_open"], [])
        self.assertEqual(r["new_gains_lost"], ["ar-1-1B"])
        self.assertFalse(r["retained_both_runs"])

    def test_empty(self):
        with self.assertRaises(ValueError):
            audit({}, {}, {}, {})

    def test_incomplete_or_extra(self):
        for i in range(3):
            for bad in ({}, {"a": "x", "z": "y"}, {"b": "x"}):
                runs = [{"a": "x"}] * 3
                runs[i] = bad
                with self.assertRaises(ValueError):
                    audit({"a": "x"}, *runs)

    def test_invalid_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "trial.csv"
            for text in ("case,result\nq,x\nq,x\n", "case,result\n", "case,result\nq,=x\n",
                         "case,page\nq,x\n", "case,result\nq,x\n", 'case,result\nq,"x\n'):
                path.write_text(text, encoding="utf-8")
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ex:
                    main(PATHS + [str(path)])
                self.assertEqual(ex.exception.code, 2)

    def test_exit_policy_and_output(self):
        for name, status in (("card", 0), ("dropoff", 1)):
            with redirect_stdout(io.StringIO()) as out:
                code = main(PATHS + [str(SAMPLE / (name + ".csv"))])
            self.assertEqual(code, status)
            self.assertEqual(json.loads(out.getvalue())["retained_both_runs"], not status)


if __name__ == "__main__":
    unittest.main()
