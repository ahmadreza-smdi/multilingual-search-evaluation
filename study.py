"""Audit one added example per language. Python 3.12+, standard library."""
import csv
import io
import itertools
from pathlib import Path
import sys

from data.corpus import IDS, LANGUAGES, load_vectors, matrix, read_texts

HERE = Path(__file__).resolve().parent
PAIRS = list(zip(IDS[::2], IDS[1::2]))
STARTS = sorted(list(itertools.product(*PAIRS)) + [
    sum(pairs, ()) for pairs in itertools.combinations(PAIRS, 4)
])
assert len(set(STARTS)) == len(STARTS) == 326


def csv_file(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def choose(candidates):
    best = max(candidates.values())
    winners = [page for page, score in candidates.items() if score == best]
    return (winners[0] if len(winners) == 1 else "-"), best


def ranking(scores, question, start, seed):
    titles = {i: scores[question, (i, -1)] for i in IDS}
    phrases = {i: scores[question, (i, seed)] for i in IDS}
    before, level = choose({i: max(titles[i], phrases[i]) if i in start else titles[i]
                            for i in IDS})
    return before, level, phrases


def add_phrase(before, level, item, score):
    if score > level:
        return item, score
    if score == level and item != before:
        return "-", level
    return before, level


def change(want, left, right):
    if left == right:
        return "kept" if left == want else "still_missed"
    if left == want:
        return "lost"
    if right == want:
        return "fixed"
    return "changed_miss"


def compare(matrices, seed):
    for start in STARTS:
        held = [(l, t, v, *ranking(matrices[l], (t, v), start, seed))
                for l in LANGUAGES for v in range(4) if v != seed for t in IDS]
        for item in IDS:
            if item in start:
                continue
            row = dict(start=" ".join(start), add=item, loss=0, fix=0, other=0, parallel=0)
            for l in LANGUAGES:
                for key in ["before", "after", "lost"]:
                    row[l + "_" + key] = 0
            shared = {}
            for l, t, v, old, score, extras in held:
                new, _ = add_phrase(old, score, item, extras[item])
                row[l + "_before"] += old == t
                row[l + "_after"] += new == t
                if old == new:
                    continue
                if old == t:
                    row["loss"] += 1
                    row[l + "_lost"] += 1
                    shared.setdefault((t, v), set()).add(l)
                elif new == t:
                    row["fix"] += 1
                else:
                    row["other"] += 1
            row["parallel"] = sum(len(langs) == 3 for langs in shared.values())
            assert sum(gains(row)) == row["fix"] - row["loss"]
            yield row


def prior(r):
    return tuple(r[l + "_before"] for l in LANGUAGES)


def gains(r):
    return tuple(r[l + "_after"] - r[l + "_before"] for l in LANGUAGES)


def strict(r):
    return min(gains(r)) > 0


def census(method, seed, rows):
    assert len(rows) == len({(r["start"], r["add"]) for r in rows}) == 2608
    for name, group in [
        ("all", rows),
        ("combined_up", [r for r in rows if sum(gains(r)) > 0]),
        ("each_up", [r for r in rows if strict(r)])
    ]:
        yield dict(method=method, example_version=seed, group=name, edits=len(group),
                   with_loss=sum(r["loss"] > 0 for r in group),
                   loss_all_languages=sum(all(r[l + "_lost"] for l in LANGUAGES) for r in group),
                   same_loss_all_languages=sum(r["parallel"] > 0 for r in group))


def selected(rows):
    top = min((r for r in rows if strict(r)),
              key=lambda r: (-r["loss"], -sum(gains(r)), r["start"], r["add"]))
    assert not any(strict(r) and not r["loss"] and gains(r) == gains(top) for r in rows)
    # Additional exploratory comparison after seeing the planned result.
    matches = [(a, b) for a in rows if strict(a) and a["loss"]
               for b in rows if not b["loss"] and prior(a) == prior(b) and gains(a) == gains(b)]
    assert len(matches) == 3 and all(a["start"] != b["start"] for a, b in matches)
    return {"atm": top, "pickup": matches[0][0], "delivery": matches[0][1]}


def detail(row, texts, matrices):
    start, add = row["start"].split(), row["add"]
    for l in LANGUAGES:
        for v in range(1, 4):
            for t in IDS:
                left, score, extra = ranking(matrices[l], (t, v), start, 0)
                right, high = add_phrase(left, score, add, extra[add])
                name = lambda k: texts[l][k, -1] if k != "-" else "-"
                yield dict(case=f"{l}-{v}-{t}", language=l, question=texts[l][t, v],
                           expected=t, before=left, after=right, outcome=change(t, left, right),
                           target_page=name(t), first_page=name(left), new_page=name(right),
                           first_score=f"{score:.8f}", new_score=f"{high:.8f}")


def build():
    texts = read_texts()
    vectors = load_vectors(texts)
    output, counts = {}, []
    for method in ("model", "text"):
        matrices = {l: matrix(texts[l], vectors, method) for l in LANGUAGES}
        for seed in range(4):
            rows = list(compare(matrices, seed))
            counts.extend(census(method, seed, rows))
            if method == "model" and seed == 0:
                output["edits.csv"] = csv_file(rows)
                samples = selected(rows)
                output["examples.csv"] = csv_file([dict(example=k, **r) for k, r in samples.items()])
                for k, r in samples.items():
                    output[k + ".csv"] = csv_file(list(detail(r, texts, matrices)))
    output["counts.csv"] = csv_file(counts)
    return output


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("Run python3 -B study.py [NEW_FOLDER] with assertions enabled.")
    results = build()
    if len(sys.argv) == 2:
        target = Path(sys.argv[1])
        target.mkdir()
        for filename, raw in results.items():
            (target / filename).write_bytes(raw)
            print("Created", filename)
    else:
        for filename, raw in results.items():
            if raw != (HERE / "results" / filename).read_bytes():
                raise SystemExit("Mismatch in " + filename)
            print("Matched", filename)
