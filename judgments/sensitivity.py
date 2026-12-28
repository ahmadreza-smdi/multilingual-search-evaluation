"""Explore best and worst case review counts on the first three results only."""
import itertools
from pathlib import Path
from result_review import assess, parse, visible
from replay import load, sheet, save, SCENARIOS
import argparse


def endings(a, b, known):
    # All consistent answers to the next question. Never use the hidden reference key here.
    state = assess(a,b,known)
    if state["next_article"] is None:
        assert state["low"]==state["high"]
        return [(0,state["low"])]
    out=[]
    for value in ("0","1"):
        child={**known,state["next_article"]:value}
        out.extend((n+1,s) for n,s in endings(a,b,child))
    return out


def explore(archive):
    gold,runs=load(archive)
    output=[]
    for name in SCENARIOS:
        groups=parse(sheet(gold,runs[name],"target"))
        for which in ("none","target","prior"):
            row=dict(example=name,judgments=which,limit=3,unjudged=0,
                     unresolved=0,min_checks=0,max_checks=0,using_original_rule=0,
                     change_min=0,change_max=0)
            for q,g in groups.items():
                a,b=visible(g,3)
                marks={d:"?" if which=="none" else str(int(d==gold[q])) if
                       (which=="prior" and d in a) or d==gold[q] else "?" for d in set(a)|set(b)}
                unknown=sorted(d for d,j in marks.items() if j=="?")
                row["unjudged"]+=len(unknown)
                ends=endings(a,b,marks)
                lengths,signs=zip(*ends)
                row["unresolved"]+=int(len(set(signs))>1)
                row["min_checks"]+=min(lengths)
                row["max_checks"]+=max(lengths)
                row["change_min"]+=min(signs)
                row["change_max"]+=max(signs)
                # Independent enumeration of every full assignment for this question.
                possible=set()
                for bits in itertools.product(("0","1"),repeat=len(unknown)):
                    vals={**marks,**dict(zip(unknown,bits))}
                    possible.add(int(any(vals[d]=="1" for d in b))-int(any(vals[d]=="1" for d in a)))
                assert possible==set(signs)
                while True:
                    selected=assess(a,b,marks)["next_article"]
                    if selected is None:
                        break
                    row["using_original_rule"]+=1
                    marks[selected]=str(int(gold[q]==selected))
            assert row["min_checks"]<=row["using_original_rule"]<=row["max_checks"]
            output.append(row)
    return output


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path)
    ap.add_argument("new_csv",type=Path)
    args=ap.parse_args()
    if args.new_csv.exists():ap.error("Choose an unused output file")
    save(args.new_csv,explore(args.archive))
