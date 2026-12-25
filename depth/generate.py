"""Recreate all search runs, original top-one counts and depth checks offline.
Use Python 3.11+ with assertions enabled. Only standard library modules are used.
"""
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
OUTPUT = ROOT / "results"
LANG = ("en", "fa", "ar")
IDS = tuple(f"{n}{s}" for n in range(1,9) for s in "AB")
GROUPS = ("every_edit", "all_languages_up", "all_up_none_lost")
WIDTHS = tuple(range(1,17))
THREE = 3

def read(name, sep=","):
    with (SOURCE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=sep))

def write(path, data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data.encode("utf-8"))

def table(path, rows, sep=","):
    stream = io.StringIO()
    writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n",delimiter=sep)
    writer.writeheader()
    writer.writerows(rows)
    write(path,stream.getvalue())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def inputs():
    for name, expected in json.loads((SOURCE/"manifest.json").read_text(encoding="utf8"))["sha256"].items():
        if digest((SOURCE/name).read_bytes()) != expected:
            raise ValueError(f"Changed input {name}")
    topics = read("data/Topics.tsv","\t")
    entries = read("data/Questions.tsv","\t")
    title = {(l,x["id"]):x[l] for x in topics for l in LANG}
    texts = {(l,int(x["version"]),x["id"]):x[l] for x in entries for l in LANG}
    wordlist = sorted(set(title.values()) | set(texts.values()))
    runtime = json.loads((SOURCE/"data/Runtime.json").read_text(encoding="utf8"))
    assert len(wordlist) == 240 and digest("\n".join(wordlist).encode()) == runtime["order_sha256"]
    vectors = (SOURCE/"data/vectors.bin").read_bytes()
    assert digest(vectors) == runtime["vectors_sha256"]
    vec = dict(zip(wordlist,struct.iter_unpack("<384d",vectors),strict=True))
    assert all(abs(math.hypot(*v)-1)<1e-10 for v in vec.values())
    # The exported query identifier does not contain its intended article.
    held = [k for k in texts if k[1]!=0]
    opaque = {k:f"q{j:03}" for j,k in enumerate(sorted(held,key=lambda k: digest(texts[k].encode())),1)}
    queries, scores = [], {}
    for l in LANG:
        for v in (1,2,3):
            for target in IDS:
                key = (l,v,target)
                qid = opaque[key]
                q = texts[key]
                def score(s):
                    return round(math.fsum(x*y for x,y in zip(vec[q],vec[s],strict=True)),8)
                scores[qid] = {doc:(score(title[l,doc]),score(texts[l,0,doc])) for doc in IDS}
                queries.append(dict(qid=qid,case="-".join(map(str,key)),language=l,query=q,
                                    intended=target,article=title[l,target]))
    assert len(queries)==144
    return queries,scores,title,texts

def ranking(scores,available):
    result = [(max(pair) if page in available else pair[0],page) for page,pair in scores.items()]
    result.sort(reverse=True)
    if len({score for score,_ in result}) != len(result):
        raise ValueError("Two documents have equal scores. Review the boundary before counting.")
    return result

def positions(queries,scores,menu):
    out=[]
    for q in queries:
        ordered=ranking(scores[q["qid"]],menu)
        ids=[t[1] for t in ordered]
        out.append((ids.index(q["intended"])+1,ids[0]))
    return out

def inspect_edit(queries,before,after,edit):
    counts = Counter()
    pairs = []
    for q,(a,old),(b,new) in zip(queries,before,after,strict=True):
        language = q["language"]
        counts[language+"_before"] += a==1
        counts[language+"_after"] += b==1
        counts[language+"_lost"] += a==1 and b!=1
        counts["loss"] += a==1 and b!=1
        counts["fix"] += a!=1 and b==1
        counts["other"] += old!=new and a!=1 and b!=1
        if q["intended"]==edit["add"]:
            assert b<=a
        else:
            assert b in (a,a+1)
        pairs.append((a,b))
    counts["parallel"] = sum(n==3 for n in Counter(q["case"][3:] for q,(a,b) in zip(queries,pairs,strict=True) if a==1 and b!=1).values())
    assert all(counts[k]==int(v) for k,v in edit.items() if k not in ("start","add")), edit
    up = all(counts[l+"_after"]>counts[l+"_before"] for l in LANG)
    return pairs, 2 if up and not counts["loss"] else (1 if up else 0)

def analyze(queries,scores):
    edits=read("results/edits.csv")
    assert len(edits)==len({(x["start"],x["add"])for x in edits})==2608
    summary = {(group,width): Counter() for group in GROUPS for width in WIDTHS}
    repeats = {(group,width): set() for group in GROUPS for width in WIDTHS}
    output=[]; omissions=[];selected=None;first=None
    cache={}
    for number,change in enumerate(edits,1):
        base=tuple(change["start"].split())
        added=change["add"]
        assert len(set(base))==8 and added not in base
        if base not in cache:
            cache[base]=positions(queries,scores,set(base))
        after=positions(queries,scores,set(base)|{added})
        pairs,group=inspect_edit(queries,cache[base],after,change)
        line = dict(edit=number,start=change["start"],add=added,category=GROUPS[group])
        if group==2 and first is None:
            first=number
        for k in WIDTHS:
            wins=sum(b<=k<a for a,b in pairs)
            lost=[q["case"] for q,(a,b) in zip(queries,pairs,strict=True) if a<=k<b]
            net=wins-len(lost)
            for key in GROUPS[:group+1]:
                rec=summary[key,k]
                rec["edits"]+=1
                rec["gained_cases"]+=wins;rec["lost_cases"]+=len(lost)
                rec["edits_any_loss"]+=bool(lost)
                rec["net_worse" if net<0 else ("net_better" if net>0 else "net_equal")]+=1
                if lost and net>=0:
                    rec["nondecreasing_with_loss"]+=1
                repeats[key,k].update((added,x)for x in lost)
            line[f"gain_{k}"]=wins
            line[f"loss_{k}"]=len(lost)
            if group==2 and k==THREE and lost:
                if selected is None:
                    selected=number
                omissions.extend(dict(edit=number,added=added,case=q)for q in lost)
        output.append(line)
    assert len(cache)==326
    measures=[]
    for key,rec in summary.items():
        group,width=key
        losses=repeats[key]
        assert rec["net_equal"]+rec["net_worse"]+rec["net_better"]==rec["edits"]
        measures.append(dict(group=group,depth=width,
            **{x:rec[x] for x in ("edits","edits_any_loss","net_worse","net_equal","net_better",
                                     "nondecreasing_with_loss","lost_cases","gained_cases")},
            distinct_lost_queries=len({q for _,q in losses}),distinct_added_articles=len({a for a,_ in losses}),
            distinct_pairs=len(losses)))
    return edits,output,measures,omissions,selected or first

def export(name,n,change,queries,scores,title,texts):
    folder=OUTPUT/name
    details=[]
    before=set(change["start"].split())
    for phase,menu in (("before",before),("after",before|{change["add"]})):
        corpus=[dict(document=l+"-"+doc,language=l,
                     example=texts[l,0,doc] if doc in menu else "",title=title[l,doc]) for l in LANG for doc in IDS]
        table(folder/(phase+".tsv"),corpus,"\t")
        run=[]
        for i,q in enumerate(queries):
            if phase=="before":
                details.append(dict(q))
            row=details[i]
            a=ranking(scores[q["qid"]],menu)
            for j,(score,d) in enumerate(a,1):
                run.append(f'{q["qid"]} Q0 {q["language"]}-{d} {j} {score:.8f} {name}_{phase}\n')
                if d==q["intended"]:
                    row[phase+"_rank"]=j
                    row[phase+"_score"]=f"{score:.8f}"
            row[phase+"_first"]=a[0][1]
        write(folder/(phase+".run"),"".join(sorted(run,key=lambda r:(r.split()[0],int(r.split()[3])))))
    table(folder/"cases.csv",details)
    return dict(name=name,edit=n,start=change["start"],add=change["add"])

def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    queries,scores,title,texts=inputs()
    edits,output,measures,omissions,choice=analyze(queries,scores)
    table(OUTPUT/"depths.csv",measures)
    table(OUTPUT/"all-edits.csv",output)
    table(OUTPUT/"lost-at-three.csv",omissions)
    byid=sorted(queries,key=lambda q:q["qid"])
    table(OUTPUT/"queries.tsv",[{k:q[k] for k in ("qid","language","query")} for q in byid],"\t")
    write(OUTPUT/"answers.qrels","".join(
        f'{q["qid"]} 0 {q["language"]}-{q["intended"]} 1\n' for q in byid))
    choices=[("screen",choice)]
    for x in read("results/examples.csv"):
        row,=[n for n,e in enumerate(edits,1) if e["start"]==x["start"] and e["add"]==x["add"]]
        choices.append((x["example"],row))
    runs=[export(name,n,edits[n-1],queries,scores,title,texts) for name,n in choices]
    table(OUTPUT/"examples.csv",runs)
    for r in measures:
        if r["depth"]==3:
            print(r["group"],r["edits_any_loss"],"/",r["edits"],"edits lost at least one article at three")
    print("Worked example",choice,"added",edits[choice-1]["add"])

if __name__=="__main__":
    main()
