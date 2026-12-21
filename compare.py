"""Check two exports against the same case list. Python 3.12+, standard library."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys


def load(path, fields):
    items = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, []) != fields:
            raise ValueError(f"{path} requires the header {','.join(fields)}")
        for line, row in enumerate(rows, 2):
            if len(row) != len(fields) or any(
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", field)
                for field in row
            ):
                raise ValueError(f"{path} has invalid codes on record {line}")
            if row[0] in items:
                raise ValueError(f"{path} repeats a case on record {line}")
            items[row[0]] = row[1:]
    if not items:
        raise ValueError(f"{path} has no cases")
    return items


def compare(manifest, before, after):
    cases = load(manifest, ["case", "language", "expected"])
    answers = [load(p, ["case", "result"]) for p in (before, after)]
    for label, rows in zip(("before", "after"), answers):
        missing = len(cases.keys() - rows.keys())
        extra = len(rows.keys() - cases.keys())
        if missing or extra:
            raise ValueError(f"{label} has {missing} missing and {extra} unexpected cases")
    groups, changes = {}, []
    for key, (language, expected) in cases.items():
        old, new = (run[key][0] for run in answers)
        counts = groups.setdefault(language, dict(total=0, before=0, after=0, lost=0, fixed=0,
                                                  kept=0, still_missed=0, changed_miss=0))
        counts["total"] += 1
        counts["before"] += old == expected
        counts["after"] += new == expected
        if old == expected:
            kind = "kept" if new == expected else "lost"
        elif new == expected:
            kind = "fixed"
        else:
            kind = "still_missed" if old == new else "changed_miss"
        counts[kind] += 1
        if old != new:
            changes.append(dict(case=key, language=language, expected=expected,
                                before=old, after=new, outcome=kind))
    return dict(by_language=groups, changes=changes,
                lost_cases=[c["case"] for c in changes if c["outcome"] == "lost"])


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest")
    cli.add_argument("before")
    cli.add_argument("after")
    cli.add_argument("--fail-on-loss", action="store_true", help="Return 1 if any correct answer was lost.")
    args = cli.parse_args(argv)
    try:
        report = compare(args.manifest, args.before, args.after)
    except (ValueError, csv.Error, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(args.fail_on_loss and bool(report["lost_cases"]))


if __name__ == "__main__":
    sys.exit(main())
