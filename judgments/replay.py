"""Rebuild the missing-judgment exercise from the pinned public ZIP. Local files only."""
import argparse
from collections import defaultdict
import csv
import hashlib
import io
from pathlib import Path
import zipfile

from result_review import HEADER, parse, visible, assess, compare
from review_queue import write as write_queue

PIN = "ca5f9559fe0032b5776e0fae3d1c9a941491b3e71b6f5e95ebcc32f6994851a8"
SCENARIOS = ("screen", "atm", "pickup", "delivery")
STATES = ("target", "prior", "full")


def load(path):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("Supply the original Samadi-Search-Depth.zip from display-depth-v1.0.0")
    results = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        def read(name):
            return z.read("Samadi-Search-Depth/results/" + name).decode("utf-8-sig").splitlines()
        labels = {q:d for q,zero,d,one in (r.split() for r in read("answers.qrels"))}
        assert len(labels) == 144
        for name in SCENARIOS:
            runs = []
            for era in ("before", "after"):
                orders = defaultdict(dict)
                for line in read(name + "/" + era + ".run"):
                    q, _, article, rank, _, _ = line.split()
                    assert article not in orders[q]
                    orders[q][article] = int(rank)
                assert orders.keys() == labels.keys()
                runs.append(orders)
            for q, answer in labels.items():
                assert set(runs[0][q]) == set(runs[1][q]) and answer in runs[0][q]
                assert len(runs[0][q]) == 16
            results[name] = runs
    return labels, results


def sheet(labels, runs, state):
    rows = [HEADER]
    for q, answer in sorted(labels.items()):
        left, right = runs[0][q], runs[1][q]
        for doc in sorted(left, key=left.get):
            mark = "1" if doc == answer else ("0" if state == "full" else "?")
            rows.append(f"{q},{doc},{left[doc]},{right[doc]},{mark}")
    return "\n".join(rows) + "\n"


def simulate(groups, limit, state, truth):
    masked = {}
    for q, group in groups.items():
        masked[q] = {
            d:(a,b,str(int(truth[q] == d)) if state == "full" or
               (state == "prior" and a <= limit) or d == truth[q] else "?")
            for d,(a,b,_) in group.items()
        }
    base = compare(masked,limit)
    initial = base["summary"]
    details = []
    for q, group in sorted(masked.items()):
        old,new = visible(group, limit)
        ratings = {d:x[2] for d,x in group.items()}
        start = base["cases"][q]
        step = start
        stream = []
        while step["next_article"] is not None:
            d = step["next_article"]
            assert ratings[d] == "?"
            ratings[d] = str(int(d == truth[q]))
            stream.append(d + "=" + ratings[d])
            step = assess(old,new,ratings)
        gold = int(truth[q] in new) - int(truth[q] in old)
        assert step["low"] == step["high"] == gold
        remaining = [d for d in sorted(set(old)|set(new)) if ratings[d] == "?"]
        assert len(remaining) + len(stream) == start["unknown"]
        details.append(dict(query_id=q, intended=truth[q], old=" ".join(old), new=" ".join(new),
                            possible=" ".join(start["outcomes"]), consulted=" ".join(stream),
                            skipped=" ".join(remaining), checks=len(stream), change=gold))
    gains = sum(d["change"]==1 for d in details)
    losses = sum(d["change"]==-1 for d in details)
    assert initial["change"][0] <= gains-losses <= initial["change"][1]
    consulted = sum(d["checks"] for d in details)
    return dict(limit=limit,known=state,queries=len(groups),
                old_min=initial["before"][0], old_max=initial["before"][1],
                new_min=initial["after"][0], new_max=initial["after"][1],
                separate_min=initial["independent_subtraction"][0],
                separate_max=initial["independent_subtraction"][1],
                paired_min=initial["change"][0],paired_max=initial["change"][1],
                gains_min=initial["gains"][0],gains_max=initial["gains"][1],
                losses_min=initial["losses"][0],losses_max=initial["losses"][1],
                open_questions=initial["unresolved"],unknown_pairs=initial["unknown_pairs"],
                decisions=consulted,skipped=initial["unknown_pairs"]-consulted,
                final_gains=gains,final_losses=losses), details


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(path, dest):
    labels, results = load(path)
    dest.mkdir(parents=True,exist_ok=False)
    summary = []
    for name, runs in results.items():
        source = sheet(labels,runs,"target")
        groups = parse(source)
        if name == "screen":
            (dest/"screen.csv").write_bytes(source.encode())
            (dest/"screen-complete.csv").write_bytes(sheet(labels,runs,"full").encode())
            prior = [HEADER]
            for q,group in groups.items():
                for d,(a,b,v) in group.items():
                    value = "0" if a <= 3 and v == "?" else v
                    prior.append(f"{q},{d},{a},{b},{value}")
            data="\n".join(prior)+"\n"
            (dest/"screen-prior-three.csv").write_bytes(data.encode())
            with (dest/"review-first.csv").open("w",encoding="utf-8",newline="") as f:
                write_queue(f,compare(parse(data),3))
        for limit in range(1,17):
            for state in STATES:
                record, details = simulate(groups,limit,state,labels)
                summary.append({"example": name, **record})
                if name == "screen" and limit == 3:
                    save(dest/("decisions-"+state+".csv"),details)
    assert len(summary) == 192
    save(dest/"results.csv",summary)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path)
    ap.add_argument("new_directory",type=Path)
    args = ap.parse_args()
    build(args.archive,args.new_directory)
