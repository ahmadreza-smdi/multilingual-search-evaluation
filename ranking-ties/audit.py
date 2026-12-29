"""Compare served ranks against two ways of re-sorting a rounded score export."""
import argparse
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
import json
from pathlib import Path
import re

SCORE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")


def records(path, width):
    with Path(path).open(encoding="utf-8-sig") as stream:
        for i, line in enumerate(stream, 1):
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) != width or any(
                len(f) > 160 or not f.isascii() or not f.isprintable() for f in fields
            ):
                raise ValueError(f"{path} line {i} needs {width} short ASCII fields")
            yield fields


def answers(path):
    gold = {}
    seen = set()
    for q, iteration, doc, grade in records(path, 4):
        if iteration != "0" or not re.fullmatch(r"-?[0-9]{1,9}", grade):
            raise ValueError("Expected qid 0 document integer_grade")
        if (q, doc) in seen:
            raise ValueError(f"Duplicate judgment for {q}")
        seen.add((q, doc))
        gold.setdefault(q, set())
        if int(grade) > 0:
            gold[q].add(doc)
    if not gold or not all(gold.values()):
        raise ValueError("Need at least one known positive per query")
    return gold


def read_run(path, gold, k):
    runs = {q: {} for q in gold}
    tag = None
    for q, marker, doc, rank, value, name in records(path, 6):
        if q not in gold or marker != "Q0" or tag not in (None, name):
            raise ValueError("Check query IDs, Q0 and the single run tag")
        tag = name
        if not re.fullmatch("[1-9][0-9]{0,8}", rank) or not SCORE.fullmatch(value):
            raise ValueError("Expected a positive rank and a finite decimal score")
        if doc in runs[q]:
            raise ValueError(f"Repeated document for {q}")
        runs[q][doc] = (int(rank), Decimal(value))
    for q, group in runs.items():
        ranks = {r for r, _ in group.values()}
        if len(group) <= k or ranks != set(range(1, len(group) + 1)):
            raise ValueError(f"{q} needs unique ranks from 1 to at least {k + 1}")
    return runs


def score_order(group, places, descending):
    with localcontext() as ctx:
        # Up to 160 mantissa characters, three exponent digits and 12 places.
        ctx.prec, ctx.Emax, ctx.Emin = 1200, 1300, -1300
        unit = Decimal(1).scaleb(-places)
        scores = {doc: s.quantize(unit, rounding=ROUND_HALF_EVEN)
                  for doc, (_, s) in group.items()}
    ids = sorted(group, reverse=descending)
    return sorted(ids, key=scores.get, reverse=True), scores


def audit(qrels, before, after, k=3, places=2):
    if k < 1 or not 0 <= places <= 12:
        raise ValueError("Use a positive k and 0 to 12 decimal places")
    gold = answers(qrels)
    runs = [read_run(path, gold, k) for path in (before, after)]
    report = {"k": k, "places": places, "queries": len(gold)}
    hits = {rule: [set(), set()] for rule in ("served", "asc", "desc")}
    for side, run in enumerate(runs):
        notes = {"score_increases": [], "raw_boundary_ties": [],
                 "rounded_boundary_ties": [], "tie_at_export_end": []}
        for q in sorted(run):
            group = run[q]
            served = sorted(group, key=lambda d: group[d][0])
            values = [group[d][1] for d in served]
            if any(a < b for a, b in zip(values, values[1:])):
                notes["score_increases"].append(q)
            raw = sorted(values, reverse=True)
            if raw[k-1] == raw[k]:
                notes["raw_boundary_ties"].append(q)
            if gold[q].intersection(served[:k]):
                hits["served"][side].add(q)
            for rule in ("asc", "desc"):
                ids, scores = score_order(group, places, rule == "desc")
                if rule == "asc" and scores[ids[k-1]] == scores[ids[k]]:
                    notes["rounded_boundary_ties"].append(q)
                    if scores[ids[k-1]] == scores[ids[-1]]:
                        notes["tie_at_export_end"].append(q)
                if gold[q].intersection(ids[:k]):
                    hits[rule][side].add(q)
        report[("before", "after")[side]] = notes
    for rule, (old, new) in hits.items():
        report[rule] = {
            "before_hits": len(old), "after_hits": len(new),
            "lost": sorted(old - new), "gained": sorted(new - old),
            "flag": bool(old - new),
            "different_before": sorted(old ^ hits["served"][0]),
            "different_after": sorted(new ^ hits["served"][1]),
        }
    report["changed"] = any(hits[rule] != hits["served"] for rule in ("asc", "desc"))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("qrels", "before", "after"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--k", type=int, default=3, help="Visible results (default 3)")
    parser.add_argument("--places", type=int, default=2, help="Decimal places (default 2)")
    parser.add_argument("--fail-on-change", action="store_true",
                        help="Return 1 if either sort changes any query's hit status")
    args = parser.parse_args()
    try:
        report = audit(args.qrels, args.before, args.after, args.k, args.places)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(args.fail_on_change and report["changed"])


if __name__ == "__main__":
    raise SystemExit(main())
