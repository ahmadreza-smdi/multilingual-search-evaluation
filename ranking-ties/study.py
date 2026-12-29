"""Replay the eight-place baseline and two score export rules. Python 3.10+."""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMITS = (1, 3, 5)
PLACES = (1, 2, 3, 4, 6, 8)
DOCS = tuple(f"{i}{side}" for i in range(1, 9) for side in "AB")
BITS = {doc: 1 << i for i, doc in enumerate(DOCS)}


def table(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def inputs():
    questions = {}
    scores = defaultdict(dict)
    for row in table("scores.csv"):
        key, doc = row["qid"], row["doc"]
        pair = row["language"], row["answer"]
        if questions.setdefault(key, pair) != pair or doc in scores[key]:
            raise ValueError(f"Inconsistent or duplicate row for {key}")
        title = Decimal(row["title"])
        scores[key][doc] = (title, max(title, Decimal(row["example"])))
    edits = table("edits.csv")
    if len(questions) != 144 or len(edits) != 2608 or any(
        set(s) != set(DOCS) for s in scores.values()
    ):
        raise ValueError("Incomplete tables")
    return questions, scores, edits


def menus(edit):
    docs = set(edit["start"].split())
    if len(docs) != 8 or edit["add"] in docs:
        raise ValueError("Unexpected article set")
    before = sum(BITS[d] for d in docs)
    return before, before | BITS[edit["add"]]


def rankings(scores, menu):
    pairs = [(pair[int(bool(menu & BITS[d]))], d) for d, pair in scores.items()]
    if len(set(s for s, d in pairs)) != len(pairs):
        raise ValueError("Reference tie")
    return sorted(pairs, reverse=True)


def hits(questions, scores, indexes, places, direction):
    """Sort once per unique index and query. Each bit marks a successful query."""
    result = {menu: [0, 0, 0] for menu in indexes}
    step = Decimal(1).scaleb(-places)
    for i, (qid, (_, wanted)) in enumerate(questions.items()):
        # Stable score sort keeps the chosen document order inside ties.
        ids = sorted(DOCS, reverse=direction == "desc")
        pairs = [(d, BITS[d], *(v.quantize(step, rounding=ROUND_HALF_EVEN)
                                for v in scores[qid][d])) for d in ids]
        for menu, masks in result.items():
            ordered = sorted(pairs, key=lambda p: p[3] if menu & p[1] else p[2],
                             reverse=True)
            rank = next(j for j, p in enumerate(ordered, 1) if p[0] == wanted)
            for j, k in enumerate(LIMITS):
                if rank <= k:
                    masks[j] |= 1 << i
    return result


def changes(hit, cases, slot):
    return [(hit[a][slot] & ~hit[b][slot], hit[b][slot] & ~hit[a][slot])
            for a, b in cases]


def compare(ref, export, edits):
    drops, adds, changed, gains, affected = [], [], [], 0, 0
    for (lost, gained), (other, new), edit in zip(ref, export, edits, strict=True):
        if lost and not other:
            drops.append(edit)
        if other and not lost:
            adds.append(edit)
        if lost != other:
            changed.append(edit)
            affected |= lost ^ other
        gains += gained != new
    return dict(reference_flags=sum(bool(x) for x, _ in ref),
                export_flags=sum(bool(x) for x, _ in export),
                removed=len(drops), added=len(adds), changed_loss_sets=len(changed),
                changed_gain_sets=gains, distinct_loss_queries=affected.bit_count(),
                distinct_edits_by_article=len({e["add"] for e in changed}))


def compute():
    questions, scores, edits = inputs()
    cases = list(map(menus, edits))
    indexes = {m for case in cases for m in case}
    baseline = hits(questions, scores, indexes, 8, "asc")
    reference = [changes(baseline, cases, i) for i in range(len(LIMITS))]
    for k, results in zip(LIMITS, reference):
        for (loss, gain), edit in zip(results, edits):
            if (loss.bit_count(), gain.bit_count()) != (
                int(edit[f"loss_{k}"]), int(edit[f"gain_{k}"])
            ):
                raise ValueError(f"Different published counts in edit {edit['edit']}")
    summary, cases_out = [], [{"edit": e["edit"], "add": e["add"]} for e in edits]
    for places in PLACES:
        for direction in ("asc", "desc"):
            hit = baseline if (places, direction) == (8, "asc") else hits(
                questions, scores, indexes, places, direction)
            if places == 8 and hit != baseline:
                raise ValueError("Reference order depends on ID")
            for slot, k in enumerate(LIMITS):
                export = changes(hit, cases, slot)
                ref = reference[slot]
                summary.append(dict(places=places, order=direction, k=k, edits=len(edits),
                                    **compare(ref, export, edits)))
                if places == 2 and k == 3:
                    for case, (a, _), (b, _) in zip(cases_out, ref, export):
                        for label, mask in (("reference", a), (direction, b)):
                            case[label] = " ".join(q for j, q in enumerate(questions)
                                                   if mask & (1 << j))
    return summary, cases_out


def export_runs(edit_number, destination):
    questions, scores, edits = inputs()
    if not 1 <= edit_number <= len(edits):
        raise ValueError("Unknown edit")
    output = {"answers.qrels": [], "before.run": [], "after.run": []}
    for qid, (language, answer) in questions.items():
        output["answers.qrels"].append(f"{qid} 0 {language}-{answer} 1\n")
        for stage, menu in zip(("before", "after"), menus(edits[edit_number - 1])):
            for rank, (score, doc) in enumerate(rankings(scores[qid], menu), 1):
                output[stage + ".run"].append(
                    f"{qid} Q0 {language}-{doc} {rank} {score:.8f} edit{edit_number}_{stage}\n")
    destination.mkdir(parents=True, exist_ok=False)
    for name, lines in output.items():
        (destination / name).write_bytes("".join(lines).encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edit", type=int, help="Export one paired example, 1 to 2608")
    parser.add_argument("--out", type=Path, help="New folder for an example")
    args = parser.parse_args()
    if args.edit is not None or args.out is not None:
        if args.edit is None or args.out is None:
            parser.error("Use --edit and --out together")
        export_runs(args.edit, args.out)
        return
    for name, records in zip(("summary.csv", "losses.csv"), compute()):
        if table(name) != [{k: str(v) for k, v in r.items()} for r in records]:
            raise ValueError(f"Reproduction failed for {name}")
        print(f"Matched {len(records):,} rows in {name}")


if __name__ == "__main__":
    main()
