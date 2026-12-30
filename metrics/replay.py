"""Reproduce the two-score study in a fresh directory. Python 3.10+."""

import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from compare_mrr import compare

HERE = Path(__file__).resolve().parent
PINS = {
    "ranking-ties/edits.csv": "be80eb204acda93c6b8b8a61366bb0174cc621cd26bc4ac27145b9f201550863",
    "ranking-ties/scores.csv": "eb8f3aef6a75f5d8a61c82a9fbf9acdd5e6d46ed1e16c35fc2373a8e7eaa3446",
    "depth/results/queries.tsv": "15fc3a934cd08f25b5f0125f1577cd626ed39b6464f1cdfa7fa02a0a83bb537f",
    "depth/results/answers.qrels": "dc69eb40e497a629c04597c4910a6572c3db65dd10cd51dfdc1fb6ba746f96a8",
    "depth/results/all-edits.csv": "e4097c064ce298fef0157d2aeed8ae17639d7f0f6f4152be3b30d73d44d8dc13",
    "data/Topics.tsv": "89c9b665bf36f7f01cbdf5b7bc511f6b3cee5cd4e872ec35ca3ac9489b729a3a",
}
LANGS = ("en", "fa", "ar")


def dump(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t" if path.suffix == ".tsv" else ","))


def run(root, out):
    for name, digest in PINS.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Different source bytes in {name}")
    out.mkdir(parents=True, exist_ok=False)
    edits = rows(root / "ranking-ties/edits.csv")
    depth = root / "depth/results"
    check = rows(depth / "all-edits.csv")
    queries = rows(depth / "queries.tsv")
    titles = {r["id"]: r for r in rows(root / "data/Topics.tsv")}
    gold = {
        q: d
        for q, _, d, _ in (
            line.split() for line in (depth / "answers.qrels").read_text().splitlines()
        )
    }
    table = defaultdict(dict)
    for r in rows(root / "ranking-ties/scores.csv"):
        key = r["qid"]
        if gold[key] != r["language"] + "-" + r["answer"]:
            raise ValueError(key)
        title = Decimal(r["title"])
        table[key][r["doc"]] = (title, max(title, Decimal(r["example"])))
    ids = [q["qid"] for q in queries]
    labels = [gold[q].split("-")[1] for q in ids]
    groups = {
        code: {q["qid"] for q in queries if q["language"] == code} for code in LANGS
    }
    if not (
        len(edits) == len(check) == 2608
        and len(ids) == len(table) == 144
        and all(len(g) == 48 for g in groups.values())
    ):
        raise ValueError("Incomplete panel")

    def ordered(q, docs):
        pairs = sorted(
            ((s[int(d in docs)], d) for d, s in table[q].items()), reverse=True
        )
        if len(set(s for s, _ in pairs)) != 16:
            raise ValueError("Missing or tied score")
        return pairs

    @lru_cache(None)
    def ranks(docs):
        return tuple(
            next(i for i, (_, d) in enumerate(ordered(q, docs), 1) if d == t)
            for q, t in zip(ids, labels, strict=True)
        )

    def menus(r):
        old = frozenset(r["start"].split())
        return old, old | {r["add"]}

    def audit(a, b, k):
        # 60 is divisible by all of 1, 2, 3, 4 and 5. No rounded comparisons.
        old = [60 // v if v <= k else 0 for v in a]
        new = [60 // v if v <= k else 0 for v in b]
        step = {code: [0, 0] for code in LANGS}
        lost, gained = [], []
        for q, x, y in zip(queries, old, new, strict=True):
            if x == y:
                continue
            change = step[q["language"]]
            change[0] += y - x
            change[1] += bool(y) - bool(x)
            if not y:
                lost.append(q["qid"])
            if not x:
                gained.append(q["qid"])
        both = sum(new) > sum(old) and len(gained) > len(lost)
        strict = all(m > 0 and h > 0 for m, h in step.values())
        return both, strict, lost, gained, sum(old), sum(new)

    summary, main, pairs = [], [], defaultdict(list)
    for k in range(1, 6):
        cohorts = {"pooled": [], "each_language": []}
        for i, (r, ref) in enumerate(zip(edits, check, strict=True), 1):
            a, b = map(ranks, menus(r))
            both, strict, lost, gained, old, new = audit(a, b, k)
            if (
                r["edit"] != str(i)
                or any(r[t] != ref[t] for t in ("start", "edit", "add"))
                or len(lost) != int(ref[f"loss_{k}"])
                or len(gained) != int(ref[f"gain_{k}"])
            ):
                raise ValueError(f"Depth mismatch at {i}, {k}")
            if both:
                cohorts["pooled"].append(lost)
            if strict:
                cohorts["each_language"].append(lost)
            if k == 3:
                hist = tuple(rank.count(t) for rank in (a, b) for t in range(1, 4))
                if both:
                    pairs[(r["start"], hist)].append((i, len(lost)))
                main.append(
                    dict(
                        edit=i,
                        add=r["add"],
                        visible_before=sum(hist[:3]),
                        visible_after=sum(hist[3:]),
                        rr_units_before=old,
                        rr_units_after=new,
                        both_up=int(both),
                        each_language_up=int(strict),
                        lost=len(lost),
                        gained=len(gained),
                        lost_ids=" ".join(lost),
                        gained_ids=" ".join(gained),
                    )
                )
        for rule, group in cohorts.items():
            summary.append(
                dict(
                    k=k,
                    rule=rule,
                    both_up=len(group),
                    with_loss=sum(map(bool, group)),
                    loss_events=sum(map(len, group)),
                    distinct_queries=len({q for line in group for q in line}),
                )
            )
    dump(out / "cutoffs.csv", summary)
    dump(out / "edits.csv", main)
    matches = []
    for (_, hist), items in pairs.items():
        missing = [i for i, n in items if n]
        kept = [i for i, n in items if not n]
        if missing and kept:
            matches.append(
                dict(
                    with_loss=min(missing),
                    without_loss=min(kept),
                    before=" ".join(map(str, hist[:3])),
                    after=" ".join(map(str, hist[3:])),
                )
            )
    matches.sort(key=lambda r: r["with_loss"])
    dump(out / "matched.csv", matches)
    eligible = [r for r in main if r["each_language_up"]]
    chosen = max(eligible, key=lambda r: r["lost"])["edit"]
    selected = (chosen, matches[0]["with_loss"], matches[0]["without_loss"])
    details, figures = [], []
    (out / "answers.qrels").write_bytes((depth / "answers.qrels").read_bytes())
    for i in selected:
        r = edits[i - 1]
        a, b = map(ranks, menus(r))
        paths = []
        for when, docs in zip(("before", "after"), menus(r), strict=True):
            name = f"edit{i}-{when}"
            path = out / (name + ".run")
            paths.append(path)
            with path.open("x", encoding="ascii", newline="") as f:
                for q in queries:
                    key = q["qid"]
                    for pos, (score, d) in enumerate(ordered(key, docs), 1):
                        f.write(
                            f"{key} Q0 {q['language']}-{d} {pos} {score:.8f} {name}\n"
                        )
        report = compare(out / "answers.qrels", *paths)
        if report["lost_all"] != sorted(main[i - 1]["lost_ids"].split()) or report[
            "gained_first"
        ] != sorted(main[i - 1]["gained_ids"].split()):
            raise ValueError("Re-export mismatch")
        for q, d, x, y in zip(queries, labels, a, b, strict=True):
            lang = q["language"]
            flag = (
                "lost"
                if x <= 3 < y
                else "gained"
                if y <= 3 < x
                else "kept"
                if x <= 3
                else "outside"
            )
            details.append(
                dict(
                    edit=i,
                    **q,
                    target=d,
                    title=titles[d][lang],
                    before=x,
                    after=y,
                    visibility=flag,
                )
            )
        for code, subset in [("all", set(ids)), *groups.items()]:
            ax = [v for q, v in zip(ids, a, strict=True) if q in subset]
            bx = [v for q, v in zip(ids, b, strict=True) if q in subset]
            u, v = Counter(ax), Counter(bx)
            hits, mrr = (
                [sum(z[j] for j in (1, 2, 3)) for z in (u, v)],
                [sum(z[j] * (6 // j) for j in (1, 2, 3)) for z in (u, v)],
            )
            figures.append(
                dict(
                    edit=i,
                    language=code,
                    n=len(subset),
                    hits_before=hits[0],
                    hits_after=hits[1],
                    sixths_before=mrr[0],
                    sixths_after=mrr[1],
                    lost=len(set(report["lost_all"]) & subset),
                    gained=len(set(report["gained_first"]) & subset),
                )
            )
    dump(out / "panels.csv", figures)
    dump(out / "questions.csv", details)
    print("Verified 2,608 edits at five cutoffs. Exported edits", *selected)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path, help="A new destination directory")
    cli.add_argument(
        "--root",
        type=Path,
        default=HERE.parent,
        help="Repository or extracted study root",
    )
    args = cli.parse_args()
    run(args.root, args.out)
