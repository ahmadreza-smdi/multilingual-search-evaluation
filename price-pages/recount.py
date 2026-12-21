"""Check the published rankings with Python 3.10+ and the included scores."""
from pathlib import Path
from collections import Counter
import csv
import json
import math

BASE = Path(__file__).resolve().parent

def rows(name):
    with (BASE/name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def read(name):
    return json.loads((BASE/name).read_text(encoding="utf-8"))

def recount():
    pages = rows("pages.csv")
    ids = [r["page"] for r in pages]
    assert len(set(ids)) == len(ids) == 281
    values = {r["page"]:set(map(int,r["cents"].split())) for r in pages}
    scores = read("scores.json")
    pairs = read("pairs.json")
    assert len(pairs)==13 and sum(bool(a) for a in values.values())==19
    data = rows("price-claims.csv")
    assert len(data)==78
    summary = {}
    for language in ("en","fa","ar"):
        assert len(scores[language])==26
        assert all(len(v)==281 and all(math.isfinite(n) and -1<=n<=1 for n in v)
                   for v in scores[language].values())
        for mode in ("all","both"):
            results = Counter()
            eligible = []
            thresholds = {2.0}
            for i,q in enumerate(pairs,1):
                relevant = set(q["pages"])
                pool = [p for p in ids if mode=="all" or set(q["amounts_cents"])<=values[p]]
                assert relevant and relevant<=set(pool)
                raw = [dict(zip(ids,scores[language][q[k]])) for k in ["original","reversed"]]
                plus,minus = [sorted(pool,key=lambda p:-s[p]) for s in raw]
                a,b = raw[0][plus[0]],raw[1][minus[0]]
                rank = min(plus.index(p)+1 for p in relevant)
                row, = [r for r in data if r["language"]==language and r["mode"]==mode and int(r["pair"])==i]
                assert (row["first_original"],row["first_reversed"])==(plus[0],minus[0])
                assert (float(row["score_original"]),float(row["score_reversed"]))==(a,b)
                assert (int(row["support_rank"]),int(row["candidates"]))==(rank,len(pool))
                assert row["support_pages"].split()==sorted(relevant)
                results["support_first"]+=rank==1
                results["support_in_three"]+=rank<=3
                results["reversed_higher"]+=b>a
                results["every_candidate_supports"]+=set(pool)==relevant
                results["one_candidate"]+=len(pool)==1
                results["same_first_page"]+=plus[0]==minus[0]
                thresholds.update([a,b])
                if rank==1 and a>b:
                    eligible.append((b,a))
            results["best_shared_cutoff"]=max(sum(lo<t<=hi for lo,hi in eligible) for t in thresholds)
            results["best_separate_cutoffs"]=len(eligible)
            summary[language+"-"+mode]=dict(results)
    return summary

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    report = recount()
    assert report==read("results.json")
    print(json.dumps(report,indent=2))
    print("All 78 comparisons matched the table.")
