"""Re-score all primary edits by fully re-ranking 16 pages from scratch."""
from collections import Counter
import csv
from itertools import combinations, product
from pathlib import Path
import sys

from data.corpus import load_vectors, matrix, read_texts

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / "results" / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def check():
    if not __debug__:
        sys.exit("Please enable assertions.")
    ids = sorted(str(k) + s for k in range(1, 9) for s in "AB")
    langs = ("en", "fa", "ar")
    queries = list(product(langs, (1, 2, 3), ids))
    books = read_texts()
    vectors = load_vectors(books)
    scores = {l: matrix(books[l], vectors, "model") for l in langs}
    base = [[scores[l][(t, v), (page, -1)] for page in ids] for l, v, t in queries]
    extras = [[scores[l][(t, v), (page, 0)] for page in ids] for l, v, t in queries]

    def predict(menu):
        winners = []
        available = [ids.index(k) for k in menu]
        for titles, examples in zip(base, extras, strict=True):
            rank = list(titles)
            for i in available:
                rank[i] = max(rank[i], examples[i])
            highest = max(rank)
            assert rank.count(highest) == 1
            winners.append(ids[rank.index(highest)])
        return winners

    rows = {(r["start"], r["add"]): r for r in read("edits.csv")}
    assert len(rows) == len(read("edits.csv")) == 2608
    losses = Counter()
    for menu in combinations(ids, 8):
        if len({k[0] for k in menu}) not in (4, 8):
            continue
        before = predict(menu)
        for add in ids:
            if add in menu:
                continue
            after = predict(menu + (add,))
            numbers, cases = Counter(), []
            for (l, v, t), a, b in zip(queries, before, after, strict=True):
                numbers[l + "_before"] += a == t
                numbers[l + "_after"] += b == t
                if a != b:
                    if a == t:
                        cases.append((l, v, t))
                        numbers[l + "_lost"] += 1
                        numbers["loss"] += 1
                    elif b == t:
                        numbers["fix"] += 1
                    else:
                        numbers["other"] += 1
            shared = Counter((v, t) for _, v, t in cases)
            numbers["parallel"] = sum(n == 3 for n in shared.values())
            stored = rows.pop((" ".join(menu), add))
            assert all(int(stored[k]) == numbers[k] for k in stored if k not in ("start", "add"))
            if all(numbers[l + "_after"] > numbers[l + "_before"] for l in langs):
                losses.update((add, f"{l}-{v}-{t}") for l, v, t in cases)
    assert not rows
    print("Matched all 2,608 primary edits. Lost cases among edits that improved all three scores")
    for (add, case), n in sorted(losses.items()):
        print(add, case, n)
    return losses


if __name__ == "__main__":
    check()
