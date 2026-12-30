"""Audit MRR and Recall changes in two ranked exports, by query and document.

Python 3.10+, standard library only. Use anonymous codes. See METHOD.md.
"""

import argparse
import json
import re
import sys
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

CODE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,159}")
SCORE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")


def fields(path, width):
    with Path(path).open(encoding="utf-8-sig") as f:
        for i, line in enumerate(f, 1):
            if line.strip():
                parts = line.split()
                if len(parts) != width or any(len(x) > 160 for x in parts):
                    raise ValueError(f"{path} line {i} requires {width} short fields")
                if not CODE.fullmatch(parts[0]) or not CODE.fullmatch(parts[2]):
                    raise ValueError(
                        f"Bad query or document code on line {i} of {path}"
                    )
                yield parts


def judgments(path):
    result, pairs = {}, set()
    for q, it, doc, rel in fields(path, 4):
        if it != "0" or not re.fullmatch(r"-?[0-9]{1,9}", rel):
            raise ValueError("Expected query 0 document integer_grade")
        if (q, doc) in pairs:
            raise ValueError(f"Duplicate judgment for {q} {doc}")
        pairs.add((q, doc))
        result.setdefault(q, set())
        if int(rel) > 0:
            result[q].add(doc)
    if not result or not all(result.values()):
        raise ValueError("Need at least one known positive per query")
    return result


def ranked(path, gold, k):
    groups = {q: {} for q in gold}
    tag = None
    for q, marker, doc, order, score, label in fields(path, 6):
        if (
            q not in gold
            or marker != "Q0"
            or not CODE.fullmatch(label)
            or tag not in (None, label)
        ):
            raise ValueError("Check query IDs, Q0 and the single run tag")
        tag = label
        if not re.fullmatch("[1-9][0-9]{0,8}", order) or not SCORE.fullmatch(score):
            raise ValueError(
                "Each row needs a positive rank and a finite decimal score"
            )
        if doc in groups[q]:
            raise ValueError(f"Repeated document for {q}")
        groups[q][doc] = (int(order), Decimal(score))
    runs, warnings = {}, []
    for q, group in sorted(groups.items()):
        if len(group) < k or {r for r, _ in group.values()} != set(
            range(1, len(group) + 1)
        ):
            raise ValueError(
                f"Need consecutive ranks from 1 through at least {k} for {q}"
            )
        ordered = sorted(group, key=lambda d: group[d][0])
        if any(group[a][1] <= group[b][1] for a, b in pairwise(ordered)):
            warnings.append(q)
        runs[q] = ordered
    return runs, warnings


def measure(positives, run, k):
    hits = {d: i for i, d in enumerate(run[:k], 1) if d in positives}
    first = min(hits.values(), default=None)
    return (
        hits,
        Fraction(1, first) if first else Fraction(0),
        Fraction(len(hits), len(positives)),
    )


def pair(before, after, n):
    x, y = before / n, after / n
    return dict(
        before=float(x),
        after=float(y),
        delta=float(y - x),
        exact=[str(x), str(y)],
        improved=y > x,
    )


def compare(qrels, before, after, k=3):
    """Treat the rank column as delivered. Never sort again by similarity score."""
    if type(k) is not int or not 1 <= k <= 1000:
        raise ValueError("k must be from 1 to 1000")
    gold = judgments(qrels)
    a, wa = ranked(before, gold, k)
    b, wb = ranked(after, gold, k)
    rr1 = rr2 = rec1 = rec2 = Fraction(0)
    lost, gained, details = [], [], []
    for q in sorted(gold):
        h, x, r = measure(gold[q], a[q], k)
        j, y, s = measure(gold[q], b[q], k)
        rr1 += x
        rr2 += y
        rec1 += r
        rec2 += s
        if h and not j:
            lost.append(q)
        if j and not h:
            gained.append(q)
        if h != j:
            details.append(
                dict(
                    query=q,
                    positives=len(gold[q]),
                    before=h,
                    after=j,
                    removed=sorted(h.keys() - j.keys()),
                    added=sorted(j.keys() - h.keys()),
                )
            )
    n = len(gold)
    return dict(
        k=k,
        queries=n,
        mrr=pair(rr1, rr2, n),
        recall=pair(rec1, rec2, n),
        lost_all=lost,
        gained_first=gained,
        lost_any=[d["query"] for d in details if d["removed"]],
        non_decreasing_score_steps=dict(before=wa, after=wb),
        changed=details,
    )


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("qrels")
    cli.add_argument("before")
    cli.add_argument("after")
    cli.add_argument("--k", default=3, type=int)
    cli.add_argument(
        "--fail-on",
        choices=("none", "empty", "removed"),
        default="none",
        help="empty: a query lost all visible positives. removed: any previously visible positive disappeared.",
    )
    args = cli.parse_args(argv)
    try:
        report = compare(args.qrels, args.before, args.after, args.k)
    except (OSError, ValueError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    if args.fail_on == "empty":
        return int(bool(report["lost_all"]))
    if args.fail_on == "removed":
        return int(bool(report["lost_any"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
