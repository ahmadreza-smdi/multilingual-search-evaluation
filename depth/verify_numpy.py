"""Optional independent calculation using NumPy. No imports from the generator or checker."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter
import numpy as np

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"source/data"
RESULTS=ROOT/"results"
LANGS=["en","fa","ar"]

def read(path):
    with path.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t" if path.suffix==".tsv" else ","))

def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    topics=read(DATA/"Topics.tsv")
    questions=read(DATA/"Questions.tsv")
    terms=sorted({q[l] for l in LANGS for q in topics+questions})
    raw=np.frombuffer((DATA/"vectors.bin").read_bytes(),dtype="<f8").reshape(len(terms),384)
    assert np.allclose(np.linalg.norm(raw,axis=1),1,rtol=0,atol=1e-10)
    # Recompute cosine similarities for the entire vocabulary at once.
    normed=raw/np.linalg.norm(raw,axis=1)[:,None]
    matrix=np.round(normed @ normed.T,8)
    at={w:i for i,w in enumerate(terms)}
    docs=[q["id"] for q in topics]
    edits=read(ROOT/"source/results/edits.csv")
    changes=read(RESULTS/"all-edits.csv")
    assert len(edits)==len(changes)==2608
    assert [e["start"] for e in edits]==[e["start"]for e in changes]
    extra=np.array([docs.index(r["add"])for r in edits])
    assert [docs[i]for i in extra]==[e["add"]for e in changes]
    before=np.array([[doc in r["start"].split()for doc in docs]for r in edits],dtype=bool)
    after=before.copy()
    after[np.arange(len(edits)),extra]=True
    assert (before.sum(axis=1)==8).all() and (after.sum(axis=1)==9).all()
    used={int(row["edit"])-1:row["name"] for row in read(RESULTS/"examples.csv")}
    qmap={q["query"]:q["qid"] for q in read(RESULTS/"queries.tsv")}
    assert len(qmap)==144
    depth_table={(r["group"],int(r["depth"])):r for r in read(RESULTS/"depths.csv")}
    checked=0
    for seed in range(4):
        ranks=[[],[]]
        langs=[];cases=[];matches={}
        for l in LANGS:
            qs=[v for v in questions if int(v["version"])!=seed]
            idx=[at[q[l]]for q in qs]
            expected=np.array([docs.index(q["id"])for q in qs])
            langs.extend([l]*len(qs))
            cases.extend([f"{l}-{v['version']}-{v['id']}" for v in qs])
            titles=matrix[np.ix_(idx,[at[t[l]]for t in topics])]
            examples={r["id"]:r[l]for r in questions if int(r["version"])==seed}
            bonus=matrix[np.ix_(idx,[at[examples[t]]for t in docs])]
            for phase,menu in enumerate((before,after)):
                label=("before","after")[phase]
                values=np.where(menu[:,None,:],np.maximum(titles,bonus),titles)
                scores=values[:,np.arange(len(qs)),expected]
                assert ((values==scores[:,:,None]).sum(axis=2)==1).all(),"Ambiguous rank"
                # A rank equals one plus the number of strictly higher scores.
                ranks[phase].append((values>scores[:,:,None]).sum(axis=2)+1)
                if seed==0:
                    for ix,name in used.items():
                        path=RESULTS/name/(label+".run")
                        if path not in matches:
                            lines=[t.split() for t in path.read_text().splitlines()]
                            assert len(lines)==2304
                            matches[path]={(q,d):(int(rank),float(s))for q,_,d,rank,s,_ in lines}
                            assert len(matches[path])==2304
                        for j,q in enumerate(qs):
                            for h,doc in enumerate(docs):
                                rank,score=matches[path][qmap[q[l]],l+"-"+doc]
                                assert score==values[ix,j,h] and rank==1+np.sum(values[ix,j]>score)
                                checked+=1
        a,b=[np.concatenate(z,axis=1)for z in ranks]
        assert a.shape==b.shape==(2608,144)
        up=np.logical_and.reduce([((b[:,np.array(langs)==l]==1).sum(1)>(a[:,np.array(langs)==l]==1).sum(1))for l in LANGS])
        safe=up & ~((a==1)&(b>1)).any(1)
        select=safe[:,None]
        lost=(a<=3)&(b>3)&select
        sales=(b<=3).sum(1)-(a<=3).sum(1)
        print("Index version",seed,"qualified",int(safe.sum()),"losing at 3",int(lost.any(1).sum()),
              "distinct cases",int(lost.any(0).sum()),"net declined",int((safe & (sales<0)).sum()))
        if seed:continue
        assert checked==18432
        for j,e in enumerate(changes):
            assert e["category"]==("all_up_none_lost" if safe[j] else ("all_languages_up" if up[j] else "every_edit"))
        for depth in range(1,17):
            gain=(a>depth)&(b<=depth)
            loss=(a<=depth)&(b>depth)
            net=gain.sum(1)-loss.sum(1)
            assert np.array_equal(gain.sum(1),[int(e[f"gain_{depth}"])for e in changes])
            assert np.array_equal(loss.sum(1),[int(e[f"loss_{depth}"])for e in changes])
            for label,mask in (("every_edit",np.ones(2608,dtype=bool)),("all_languages_up",up),("all_up_none_lost",safe)):
                row=depth_table[label,depth]
                ids,cols=np.where(loss&mask[:,None])
                assert [int(row[field])for field in list(row)[2:]]==[
                    mask.sum(),loss.any(1)[mask].sum(),(net[mask]<0).sum(),(net[mask]==0).sum(),
                    (net[mask]>0).sum(),(loss.any(1)&mask&(net>=0)).sum(),len(ids),gain[mask].sum(),
                    len(set(cols)),len(set(extra[ids])),len(set(zip(cols,extra[ids])))]
        assert Counter((i+1,docs[extra[i]],cases[j])for i,j in zip(*np.where(lost)))==Counter(
            (int(v["edit"]),v["added"],v["case"])for v in read(RESULTS/"lost-at-three.csv"))
        print("Verified all 48 depth summaries and",checked,"exported scores and ranks.")

if __name__=="__main__":main()
