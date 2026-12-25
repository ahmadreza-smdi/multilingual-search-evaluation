"""Identify gains and losses for paired ranked results with one intended answer per query."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent/"results"

def records(path,n):
    with Path(path).open(encoding="utf-8-sig") as f:
        for line_no,raw in enumerate(f,1):
            if not raw.strip():continue
            fields=raw.split()
            if len(fields)!=n or any(not token.isprintable()for token in fields):
                raise ValueError(f"{path} line {line_no} needs {n} printable fields")
            yield fields

def intended(path):
    gold={}
    for qid,zero,doc,value in records(path,4):
        if qid in gold or (zero,value)!=("0","1"):
            raise ValueError("Provide exactly one row per query, formatted as qid 0 document 1")
        gold[qid]=doc
    if not gold:raise ValueError("Missing intended answers")
    return gold

def ranked(path,gold,k):
    grouped={}
    tag=None
    for qid,q0,doc,r,s,run in records(path,6):
        if qid not in gold:raise ValueError("Query absent from the answer file")
        if tag is None:tag=run
        if tag!=run or q0!="Q0":raise ValueError("Use one named run per file, with Q0 in column two")
        if not re.fullmatch("[1-9][0-9]{0,8}",r):raise ValueError("Ranks must be positive integers")
        if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",s):
            raise ValueError("Invalid score")
        try:
            score=Decimal(s)
        except InvalidOperation as err:
            raise ValueError("Invalid score") from err
        if not score.is_finite():raise ValueError("Use finite scores")
        group=grouped.setdefault(qid,{})
        if int(r) in group:raise ValueError(f"Repeated rank for {qid}")
        group[int(r)]=(score,doc)
    if set(grouped)!=set(gold):raise ValueError("Run and answer file have different query sets")
    result={}
    for qid,rows in grouped.items():
        if len(rows)<k or set(rows)!=set(range(1,len(rows)+1)):
            raise ValueError(f"{qid} must have consecutive ranks from one through at least {k}")
        ordered=[rows[j]for j in range(1,len(rows)+1)]
        if any(x[0]<=y[0]for x,y in zip(ordered,ordered[1:])):
            raise ValueError(f"Scores for {qid} must strictly decrease. Resolve ties before comparing.")
        result[qid]={doc:n for n,(_,doc) in enumerate(ordered,1)}
        if len(result[qid])!=len(rows):raise ValueError(f"Repeated document for {qid}")
    return result

def compare(qrels,before,after,k=3,*,complete=True):
    if type(k) is not int or k<1:raise ValueError("Depth must be a positive integer")
    gold=intended(qrels)
    first=ranked(before,gold,k)
    second=ranked(after,gold,k)
    gained=[];lost=[];kept=missed=0
    for q,key in sorted(gold.items()):
        a,b=first[q],second[q]
        if complete and (a.keys()!=b.keys() or key not in a):
            raise ValueError(f"Expected identical full candidate sets including the intended answer for {q}")
        old,new=a.get(key),b.get(key)
        item=dict(query=q,article=key,before_rank=old,after_rank=new)
        was=old is not None and old<=k
        now=new is not None and new<=k
        if was and now:kept+=1
        elif was:lost.append(item)
        elif now:gained.append(item)
        else:missed+=1
    return dict(depth=k,queries=len(gold),mode="paired" if complete else "prefix",
                before=kept+len(lost),after=kept+len(gained),
                kept=kept,missed_both=missed,lost=lost,gained=gained)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--answers",type=Path,default=ROOT/"answers.qrels")
    for name in ("before","after"):
        p.add_argument("--"+name,type=Path,default=ROOT/"screen"/(name+".run"))
    p.add_argument("--depth",type=int,default=3)
    p.add_argument("--prefix",action="store_true",help="Accept different candidate sets with at least depth results per query. A null rank means absent from the submitted list.")
    args=p.parse_args()
    try:result=compare(args.answers,args.before,args.after,args.depth,complete=not args.prefix)
    except (ValueError,OSError) as err:p.error(str(err))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
