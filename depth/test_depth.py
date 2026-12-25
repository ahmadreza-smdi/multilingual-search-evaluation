"""Offline tests for the paired runs and the paper's displayed comparisons."""
import csv
import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from compare_runs import compare
from generate import ROOT, OUTPUT, inputs, read

def rows(path):
    with path.open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))

def published(k,example="screen"):
    d=OUTPUT/example
    return compare(OUTPUT/"answers.qrels",d/"before.run",d/"after.run",k)

class Reference(unittest.TestCase):
    def test_manifest(self):
        queries,_,_,_=inputs()
        self.assertEqual(len(queries),144)
        self.assertEqual(len({q["query"]for q in queries}),144)

    def test_known_example(self):
        r=published(3)
        self.assertEqual((r["before"],r["after"],r["kept"],r["missed_both"]),(123,126,122,17))
        self.assertEqual(len(r["gained"]),4)
        self.assertEqual(r["lost"],[dict(query="q095",article="fa-6B",before_rank=3,after_rank=4)])

    def test_known_one(self):
        r=published(1)
        self.assertEqual((r["before"],r["after"],len(r["lost"])),(77,82,0))

    def test_known_four(self):
        r=published(4)
        self.assertEqual((r["before"],r["after"],len(r["lost"])),(131,132,3))
        self.assertFalse(any(x["query"]=="q095"for x in r["lost"]))

    def test_original_edits(self):
        for row in read("results/examples.csv"):
            result=published(1,row["example"])
            for when in ("before","after"):
                self.assertEqual(result[when],sum(int(row[l+"_"+when])for l in ("en","fa","ar")))
            self.assertEqual(len(result["lost"]),int(row["loss"]))
            self.assertEqual(len(result["gained"]),int(row["fix"]))

    def test_full_rankings(self):
        lineups=rows(OUTPUT/"all-edits.csv")
        for example in rows(OUTPUT/"examples.csv"):
            n=int(example["edit"])-1
            key=example["name"]
            case=rows(OUTPUT/key/"cases.csv")
            self.assertEqual(len(case),144)
            for k in range(1,17):
                r=published(k,key)
                self.assertEqual(len(r["lost"]),int(lineups[n]["loss_"+str(k)]))
                self.assertEqual(len(r["gained"]),int(lineups[n]["gain_"+str(k)]))
                for when in ("before","after"):
                    self.assertEqual(r[when],sum(int(q[when+"_rank"])<=k for q in case))

    def test_single_promotion(self):
        for example in rows(OUTPUT/"examples.csv"):
            for r in rows(OUTPUT/example["name"]/"cases.csv"):
                a,b=int(r["before_rank"]),int(r["after_rank"])
                if r["intended"]==example["add"]:self.assertLessEqual(b,a)
                else:self.assertIn(b,[a,a+1])

    def test_cohort(self):
        changes=rows(OUTPUT/"all-edits.csv")
        self.assertEqual(len(changes),2608)
        selected=[r for r in changes if r["category"]=="all_up_none_lost"]
        self.assertEqual(len(selected),276)
        losses=[r for r in selected if int(r["loss_3"])]
        self.assertEqual(len(losses),232)
        self.assertEqual(losses[0]["edit"],"281")
        self.assertEqual(sum(int(r["loss_3"])>int(r["gain_3"])for r in selected),32)
        self.assertEqual(len({r["case"]for r in rows(OUTPUT/"lost-at-three.csv")}),6)

    def test_reader(self):
        doc=(ROOT/"Samadi-Search-Depth.html").read_text(encoding="utf8")
        data=json.loads(doc.split('id="dataset" type="application/json">')[1].split('</script>')[0])
        bydepth=[r for r in rows(OUTPUT/"depths.csv") if r["group"]=="all_up_none_lost"]
        self.assertEqual(data["byDepth"],[{k:int(v)for k,v in r.items()if k!="group"}for r in bydepth])
        for r,display in zip(rows(OUTPUT/"screen/cases.csv"),data["rows"],strict=True):
            for k,v in r.items(): self.assertEqual(str(display[k]),v)
            self.assertEqual(display["parallel"][r["language"]],r["query"])
        for phase in ("before","after"):
            run=(OUTPUT/"screen"/(phase+".run")).read_text().splitlines()
            index={q["qid"]:q for q in data["rows"]}
            for line in run:
                q,_,doc,n,s,_=line.split()
                self.assertEqual(index[q][phase][int(n)-1],[doc[3:],float(s)])

GOLD="q 0 b 1\n"
A="q Q0 a 1 0.4 before\nq Q0 b 2 0.3 before\n"
B="q Q0 b 1 0.7 after\nq Q0 a 2 0.2 after\n"

class TestInputs(unittest.TestCase):
    def trial(self,answers=GOLD,old=A,new=B,k=1,complete=True):
        with tempfile.TemporaryDirectory() as tmp:
            files=[Path(tmp)/label for label in ("answers","one","two")]
            for p,txt in zip(files,[answers,old,new]):p.write_text(txt,encoding="utf8")
            return compare(*files,k,complete=complete)

    def test_reordered(self):
        self.assertEqual(self.trial(old="\n".join(reversed(A.splitlines()))),self.trial())

    def test_prefix(self):
        r=self.trial(old=A.splitlines()[0],new=B.splitlines()[0],complete=False)
        self.assertIsNone(r["gained"][0]["before_rank"])
        self.assertEqual(r["gained"][0]["after_rank"],1)

    def test_no_guesses(self):
        with self.assertRaises(ValueError):self.trial(old=A.splitlines()[0],new=B.splitlines()[0])

    def test_unicode(self):
        r=self.trial(answers=GOLD.replace("q","پرسش"),old=A.replace("q","پرسش"),new=B.replace("q","پرسش"))
        self.assertEqual(r["gained"][0]["query"],"پرسش")

    def test_score_precision(self):
        self.trial(old=A.replace("0.4","0.3000000000000000000001"))

def invalid(case,kw):
    def check(self):
        with self.assertRaises(ValueError):self.trial(**kw)
    setattr(TestInputs,"test_reject_"+case,check)

for name,values in {
    "blank_gold":dict(answers=""),
    "repeated_gold":dict(answers=GOLD+GOLD),
    "multiple_relevant":dict(answers=GOLD+"q 0 a 1\n"),
    "nonbinary":dict(answers="q 0 a 2"),
    "absent_key":dict(answers="q 0 c 1"),
    "new_only":dict(new=B+"x Q0 a 1 0.3 after"),
    "wrong_id":dict(old=A.replace("q ","y ")),
    "missing_query":dict(old=""),
    "missing_even_prefix":dict(old="",complete=False),
    "same_doc":dict(old=A.replace("b 2","a 2")),
    "repeat_rank":dict(new=B.replace("a 2","a 1")),
    "gap":dict(old=A.replace("b 2","b 3")),
    "score_tie":dict(new=B.replace("0.2","0.7")),
    "reversed":dict(new=B.replace("0.2","0.8")),
    "nonfinite":dict(new=B.replace("0.7","NaN")),
    "inf":dict(new=B.replace("0.7","inf")),
    "score_syntax":dict(new=B.replace("0.7","0_7")),
    "short":dict(old=A.splitlines()[0],complete=False,k=2),
    "changed_docs":dict(new=B.replace("a 2","c 2")),
    "format":dict(new=B+"x\n"),
    "wrong_tag":dict(old=A.replace("before","first",1)),
    "bad_column":dict(new=B.replace("Q0","0")),
    "depth_zero":dict(k=0),"depth_float":dict(k=1.5),"depth_17":dict(k=17),
}.items():invalid(name,values)

if __name__=="__main__":unittest.main()
