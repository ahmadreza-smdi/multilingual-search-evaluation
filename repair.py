"""Exploratory second edit after each of 19 gains with losses. No new training."""
from itertools import product
from pathlib import Path
import sys
from data.corpus import IDS, LANGUAGES, load_vectors, matrix, read_texts
from study import choose, csv_file
from crosscheck import read


def repairs():
    books = read_texts()
    vectors = load_vectors(books)
    scores = {l: matrix(books[l], vectors, "model") for l in LANGUAGES}
    questions = list(product(LANGUAGES, (1, 2, 3), IDS))

    def hits(menu):
        ok = set()
        for l, v, t in questions:
            q, mat = (t, v), scores[l]
            candidates = {k: mat[q, (k, -1)] for k in IDS}
            for k in menu:
                candidates[k] = max(candidates[k], mat[q, (k, 0)])
            winner, _ = choose(candidates)
            if winner == t:
                ok.add(f"{l}-{v}-{t}")
        return ok

    rows = []
    for r in read("edits.csv"):
        if not int(r["loss"]) or not all(int(r[l + "_after"]) > int(r[l + "_before"]) for l in LANGUAGES):
            continue
        start = r["start"].split()
        nine = start + [r["add"]]
        base, one = hits(start), hits(nine)
        assert len(base - one) == int(r["loss"]) and len(one - base) == int(r["fix"])
        for k in IDS:
            if k in nine:
                continue
            two = hits(nine + [k])
            rows.append(dict(start=r["start"], first=r["add"], second=k,
                             counterpart=int(k[0] == r["add"][0]),
                             base=len(base), one=len(one), two=len(two),
                             original_losses=" ".join(sorted(base - one)),
                             recovered=len((base - one) & two),
                             recovered_cases=" ".join(sorted((base - one) & two)),
                             remaining_losses=" ".join(sorted((base - one) - two)),
                             given_up=" ".join(sorted(one - two)),
                             other_fixes=" ".join(sorted(two - (base | one))),
                             safe_on_sample=int((base | one) <= two)))
    return rows


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Please enable assertions.")
    rows = repairs()
    assert len(rows) == 133
    text = csv_file(rows)
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open("xb") as file:
            file.write(text)
    elif len(sys.argv) == 1:
        assert text == (Path(__file__).parent / "results" / "repairs.csv").read_bytes()
    else:
        sys.exit("Run python3 -B repair.py [NEW_FILE]")
    for label, code in [("Paired topic", 1), ("Other topics", 0)]:
        group = [r for r in rows if r["counterpart"] == code]
        print(label, sum(r["safe_on_sample"] for r in group), "of", len(group),
              "restored all losses and kept every correct result")
