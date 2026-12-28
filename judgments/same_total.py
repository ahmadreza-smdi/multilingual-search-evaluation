"""What can two totals conceal? Rebuild the 64 label combinations for edit 281."""
import argparse
import csv
import io
import itertools
from pathlib import Path

from result_review import compare, parse, visible


DATA = Path(__file__).resolve().parent / "results"


def loss_range(questions, before, after):
    """Tight bounds for binary outcomes on exactly the same questions."""
    if any(type(x) is not int for x in (questions, before, after)):
        raise ValueError("Supply whole numbers")
    if questions < 1 or not 0 <= before <= questions or not 0 <= after <= questions:
        raise ValueError("Both totals must be between zero and the number of questions")
    return max(0, before - after), min(before, questions - after)


def review_points(groups):
    """Identify only the unknown labels needed to fix both totals in this example."""
    checks = []
    for query, records in sorted(groups.items()):
        old, new = visible(records, 3)
        if any(records[a][2] == "?" for a in old):
            raise ValueError("This example assumes the old screen has been reviewed")
        if any(records[a][2] == "1" for a in new):
            continue
        remaining = [a for a in new if records[a][2] == "?"]
        if len(remaining) > 1:
            raise ValueError("This worked example needs at most one open label per question")
        if remaining:
            checks.append((query, remaining[0]))
    return checks


def combinations(groups):
    checks = review_points(groups)
    if len(checks) != 6:
        raise ValueError("Expected the six open decisions for the top three in edit 281")
    for number, bits in enumerate(itertools.product("01", repeat=6)):
        new = {q: row.copy() for q, row in groups.items()}
        row = {"case": f"case-{number:02d}"}
        for (q, article), bit in zip(checks, bits):
            row[q + "_" + article] = bit
            a, b, label = new[q][article]
            new[q][article] = (a, b, bit)
        result = compare(new, 3)
        info = result["summary"]
        for field in ("before", "after", "gains", "losses", "change"):
            lo, hi = info[field]
            if lo != hi:
                raise ValueError("Unresolved outcome")
            row[field] = lo
        lost = [q for q, record in result["cases"].items() if record["outcomes"] == ["loss"]]
        row["lost_id"] = " ".join(lost)
        row["other_unknown_pairs"] = info["unknown_pairs"]
        yield row


def rebuild():
    groups = parse((DATA / "screen-prior-three.csv").read_text(encoding="utf-8"))
    rows = list(combinations(groups))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--totals", type=int, nargs=3, metavar=("QUESTIONS", "BEFORE", "AFTER"))
    args = parser.parse_args()
    if args.totals is not None:
        try:
            low, high = loss_range(*args.totals)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Previously successful questions that could have lost their answer: {low} to {high}")
    else:
        if rebuild() != (DATA / "same-total.csv").read_bytes():
            raise SystemExit("The six decisions no longer reproduce the table")
        print("Verified 64 hypothetical combinations at three results per question.")
