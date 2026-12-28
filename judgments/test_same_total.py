"""Independent checks for the buyer's same-total exercise."""
from collections import Counter
import csv
from itertools import product
import unittest

from same_total import DATA, loss_range, rebuild, review_points, combinations
from result_review import parse


def example(name="screen-prior-three"):
    return parse((DATA / (name + ".csv")).read_text(encoding="utf-8"))


class SameTotal(unittest.TestCase):
    def test_bounds_exhaustive(self):
        for size in range(1, 7):
            observed = {}
            for choices in product(range(4), repeat=size):
                a = {i for i, v in enumerate(choices) if v in (1, 3)}
                b = {i for i, v in enumerate(choices) if v in (2, 3)}
                observed.setdefault((len(a), len(b)), set()).add(len(a - b))
            for (a, b), values in observed.items():
                lo, hi = loss_range(size, a, b)
                self.assertEqual(values, set(range(lo, hi + 1)))
        self.assertEqual(loss_range(144, 123, 126), (0, 18))
        self.assertEqual(loss_range(144, 123, 127), (0, 17))

    def test_bad_totals(self):
        for values in ((0, 0, 0), (1, 0, 2), (1, -1, 0), (1, True, 0), (2, 0.1, 1)):
            with self.assertRaises(ValueError):
                loss_range(*values)

    def test_unsupported_states(self):
        with self.assertRaises(ValueError):
            review_points(example("screen"))
        with self.assertRaises(ValueError):
            list(combinations(example("screen-complete")))
        groups = example()
        groups["q095"]["fa-1A"] = (2, 5, "0")
        groups["q095"]["extra"] = (None, 2, "?")
        with self.assertRaises(ValueError):
            review_points(groups)

    def test_original_labels(self):
        complete = example("screen-complete")
        points = review_points(example())
        self.assertEqual(len(points), 6)
        self.assertEqual([complete[q][doc][2] for q, doc in points], ["0"] * 6)
        self.assertEqual(rebuild(), (DATA / "same-total.csv").read_bytes())

    def test_each_outcome_using_sets(self):
        groups = example()
        with (DATA / "same-total.csv").open(newline="", encoding="utf-8") as file:
            table = list(csv.DictReader(file))
        self.assertEqual(len(table), 64)
        self.assertEqual(len({tuple(r[k] for k in r if k.startswith("q")) for r in table}), 64)
        self.assertEqual(Counter(r["lost_id"] for r in table), {"": 32, "q095": 32})
        for row in table:
            for default in ("0", "1"):
                before, after = set(), set()
                for q, articles in groups.items():
                    for doc, (old, new, label) in articles.items():
                        value = row.get(q + "_" + doc, default) if label == "?" else label
                        if value == "1":
                            if old is not None and old <= 3:
                                before.add(q)
                            if new is not None and new <= 3:
                                after.add(q)
                self.assertEqual((len(before), len(after)), (123, int(row["after"])))
                self.assertEqual(len(after - before), int(row["gains"]))
                self.assertEqual(sorted(before - after), row["lost_id"].split())
                self.assertGreater(len(after), len(before))
                self.assertEqual(row["other_unknown_pairs"], "12")

    def test_two_equal_totals(self):
        cases = {r["case"]: r for r in combinations(example())}
        a, b = cases["case-01"], cases["case-16"]
        self.assertEqual(a["after"], b["after"])
        self.assertEqual((a["after"], a["gains"], a["losses"]), (127, 5, 1))
        self.assertEqual((b["after"], b["gains"], b["losses"]), (127, 4, 0))


if __name__ == "__main__":
    unittest.main()
