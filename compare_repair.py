"""Check a top-result export against two earlier runs. Python 3.12+, standard library."""
import argparse
import csv
import json
import sys

from compare import load


def audit(cases, original, edit, candidate):
    """Inputs map the same case IDs to expected or returned page IDs."""
    if not cases:
        raise ValueError("An empty test cannot establish retention")
    for label, run in (("original", original), ("edit", edit), ("candidate", candidate)):
        missing = len(cases.keys() - run.keys())
        extra = len(run.keys() - cases.keys())
        if missing or extra:
            raise ValueError(f"{label} has {missing} missing and {extra} unexpected cases")

    def hits(run):
        return {key for key, target in cases.items() if run[key] == target}

    first, second, last = map(hits, (original, edit, candidate))
    prior = first | second
    return {
        "cases": len(cases),
        "correct": [len(first), len(second), len(last)],
        "correct_in_either_prior_run": len(prior),
        "original_losses_recovered": sorted((first - second) & last),
        "original_losses_still_open": sorted(first - second - last),
        "new_gains_lost": sorted(second - first - last),
        "lost_after_two_successes": sorted((first & second) - last),
        "first_correct_on_candidate": sorted(last - prior),
        "missed_in_all_three": len(cases.keys() - prior - last),
        "retained_previous_run": second <= last,
        "retained_both_runs": prior <= last,
    }


def compare(manifest, original, edit, candidate):
    cases = load(manifest, ["case", "language", "expected"])
    targets = {key: expected for key, (_, expected) in cases.items()}

    def answers(path):
        return {key: answer for key, (answer,) in load(path, ["case", "result"]).items()}

    return audit(targets, answers(original), answers(edit), answers(candidate))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "original", "edit", "candidate"):
        cli.add_argument(name)
    args = cli.parse_args(argv)
    try:
        report = compare(args.manifest, args.original, args.edit, args.candidate)
    except (ValueError, csv.Error, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["retained_both_runs"] else 1


if __name__ == "__main__":
    sys.exit(main())
