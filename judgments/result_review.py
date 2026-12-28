"""Compare paired search screens when some question–article judgments are missing.

Ahmadreza Samadi. Python 3.9+, standard library. Read-only local input. JSON on stdout.
"""
import argparse
import json
from pathlib import Path
import re

HEADER = "query_id,article_id,before,after,judgment"
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,47}")
RANK = re.compile(r"[1-9][0-9]{0,2}")
OUTCOMES = ("loss", "gain", "both", "neither")
MAX_BYTES = 2_000_000
MAX_ROWS = 10_000


def parse(text):
    """Strict, unquoted UTF-8 CSV. A dash means outside the supplied prefix."""
    if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Use at most 2,000,000 bytes")
    lines = text.removeprefix("\ufeff").replace("\r\n", "\n").removesuffix("\n").split("\n")
    if lines[0] != HEADER or not 1 <= len(lines)-1 <= MAX_ROWS:
        raise ValueError("Use the exact header and 1 to 10,000 records")
    groups = {}
    for number, line in enumerate(lines[1:], 2):
        fields = line.split(",")
        if len(fields) != 5:
            raise ValueError(f"Row {number}: expected five unquoted fields")
        q, article, a, b, value = fields
        if not ID.fullmatch(q) or not ID.fullmatch(article):
            raise ValueError(f"Row {number}: invalid ID")
        if value not in {"0", "1", "?"}:
            raise ValueError(f"Row {number}: use 1, 0 or ?")
        if a == b == "-" or any(s != "-" and not RANK.fullmatch(s) for s in (a,b)):
            raise ValueError(f"Row {number}: use ranks 1 to 999 or a dash on one side")
        group = groups.setdefault(q, {})
        if article in group:
            raise ValueError(f"Row {number}: repeated question and article pair")
        group[article] = (int(a) if a != "-" else None, int(b) if b != "-" else None, value)
    for q, group in groups.items():
        for side in (0,1):
            ranks = sorted(x[side] for x in group.values() if x[side] is not None)
            if not ranks or ranks != list(range(1, len(ranks)+1)):
                raise ValueError(f"{q}: both runs need unique, consecutive ranks from one")
    return groups


def visible(group, limit):
    if type(limit) is not int or not 1 <= limit <= 999:
        raise ValueError("Display limit must be an integer from 1 to 999")
    def top(side):
        values = sorted((x[side], doc) for doc, x in group.items()
                        if x[side] is not None and x[side] <= limit)
        if len(values) != limit:
            raise ValueError("A list is shorter than the requested display limit")
        return [doc for _,doc in values]
    return top(0), top(1)


def assess(old, new, judgments):
    """Return feasible joint outcomes using one value per shared question and article."""
    def screen(ids):
        return any(judgments[d] == "1" for d in ids), {d for d in ids if judgments[d] == "?"}
    a, x = screen(old)
    b, y = screen(new)
    flags = {
        "loss": not b and (a or bool(x-y)),
        "gain": not a and (b or bool(y-x)),
        "both": (a or bool(x)) and (b or bool(y)),
        "neither": not a and not b,
    }
    outcomes = [k for k in OUTCOMES if flags[k]]
    direction = {"loss": -1, "gain": 1, "both": 0, "neither": 0}
    shifts = sorted({direction[k] for k in outcomes})
    assert shifts
    pick = None
    if len(shifts) > 1:
        order = [d for d in old if d in x-y and not a]
        order += [d for d in new if d in y-x and not b]
        order += [d for d in old if d in x & y]
        pick = order[0]
    return dict(outcomes=outcomes, low=min(shifts), high=max(shifts),
                before=[int(a), int(a or bool(x))], after=[int(b), int(b or bool(y))],
                unknown=len(x|y), next_article=pick)


def compare(groups, limit):
    records = {}
    for q, group in sorted(groups.items()):
        try:
            old, new = visible(group, limit)
        except ValueError as exc:
            raise ValueError(f"{q}: {exc}") from exc
        records[q] = assess(old, new, {d:r[2] for d,r in group.items()})
    def total(field, index):
        return sum(v[field][index] for v in records.values())
    def bounds(field):
        return [total(field,i) for i in (0,1)]
    def count(category):
        return [sum(v["outcomes"] == [category] for v in records.values()),
                sum(category in v["outcomes"] for v in records.values())]
    a, b = bounds("before"), bounds("after")
    info = dict(limit=limit, questions=len(groups), before=a, after=b,
                change=[sum(v[k] for v in records.values()) for k in ("low","high")],
                independent_subtraction=[b[0]-a[1], b[1]-a[0]],
                gains=count("gain"), losses=count("loss"),
                unknown_pairs=sum(v["unknown"] for v in records.values()),
                unresolved=sum(v["low"] != v["high"] for v in records.values()))
    return {"summary":info, "cases":records}


def main():
    ap = argparse.ArgumentParser(description="Bound changes to search success when results still need review.")
    ap.add_argument("csv", type=Path)
    ap.add_argument("--limit", default=3, type=int)
    args = ap.parse_args()
    try:
        with args.csv.open("rb") as f:
            text = f.read(MAX_BYTES + 1).decode("utf-8")
        results = compare(parse(text), args.limit)
    except (ValueError, OSError) as exc:
        ap.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
