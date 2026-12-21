"""Run with python3 -B -m unittest inside price-pages."""
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path
import unittest

import selection as s

HERE = Path(__file__).resolve().parent


class Controls(unittest.TestCase):
    def test_partial(self):
        self.assertEqual(s.distribution([(2, 3), (3, 5)]), {0: 2, 1: 7, 2: 6})

    def test_forced(self):
        self.assertEqual(s.distribution([(1, 1), (2, 2), (0, 3)]), {2: 6})

    def test_empty(self):
        self.assertEqual(s.distribution([]), {0: 1})
        with self.assertRaises(ValueError):
            s.summarize([])

    def test_invalid(self):
        for row in [(1, 0), (3, 2), (-1, 2), (1.1, 2), (1, 2.5)]:
            with self.assertRaises(ValueError):
                s.distribution([row])

    def test_tied(self):
        r = s.compare("p", "p", {"p"}, {"p": .6}, {"p": .6})
        self.assertTrue(r["same_support"] and r["tied"])
        self.assertFalse(r["higher_on_same_support"] or r["reversal_higher"])

    def test_unsupported(self):
        r = s.compare("p", "p", {"q"}, {"p": .1}, {"p": .9})
        self.assertTrue(r["same_winner"] and r["reversal_higher"])
        self.assertFalse(r["same_support"] or r["higher_on_same_support"])

    def test_two_supporting_pages(self):
        r = s.compare("p", "q", {"p", "q"}, {"p": .6}, {"q": .7})
        self.assertTrue(r["original_hit"] and r["reversal_higher"])
        self.assertFalse(r["same_winner"] or r["higher_on_same_support"])


class Example(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.analyze()
        cls.pages = cls.data["details"]

    def test_saved(self):
        self.assertEqual(self.data, json.loads((HERE / "selection.json").read_text()))

    def test_crossed_pair(self):
        a, b = self.pages[0], self.pages[9]
        self.assertEqual(a["pool"], b["pool"])
        self.assertTrue(set(a["supports"]).isdisjoint(b["supports"]))

    def test_difficulty(self):
        self.assertEqual([x["pair"] for x in self.pages if x["pool"] != x["supports"]], [1, 10, 13])
        self.assertEqual(sum(len(x["pool"]) == 1 for x in self.pages), 6)

    def test_enumerate(self):
        count = Counter(sum(page in row["supports"] for page, row in zip(pick, self.pages))
                        for pick in product(*(row["pool"] for row in self.pages)))
        self.assertEqual(count, {10: 16, 11: 48, 12: 48, 13: 16})
        self.assertEqual({str(k): v for k, v in count.items()}, self.data["all"]["ways"])
        self.assertEqual(self.data["all"]["expected"], "23/2")
        self.assertEqual(self.data["all"]["all_hit_fraction"], "1/8")

    def test_scores(self):
        with (HERE / "price-claims.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = [r for r in csv.DictReader(stream) if r["mode"] == "both"]
        self.assertEqual(len(rows), 39)
        for r in rows:
            record = self.pages[int(r["pair"]) - 1]
            first, second = record[r["language"] + "_pages"]
            self.assertEqual([first, second], [r["first_original"], r["first_reversed"]])
            self.assertIn(first, record["supports"])
            self.assertIn(second, record["supports"])
            self.assertEqual(record[r["language"]]["reversal_higher"],
                             float(r["score_reversed"]) > float(r["score_original"]))


if __name__ == "__main__":
    unittest.main()
