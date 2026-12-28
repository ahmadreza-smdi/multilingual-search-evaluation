import itertools
import unittest
from pathlib import Path
from result_review import HEADER, assess, compare, parse
from replay import simulate
from review_queue import queue

ROOT=Path(__file__).resolve().parent
SAMPLE="q,a,1,2,?\nq,b,2,-,1\nq,c,-,1,0\n"


def exhaustive():
    ids="abcd"
    for i in range(1,5):
        for a in itertools.combinations(ids,i):
            for b in itertools.combinations(ids,i):
                docs=sorted(set(a)|set(b))
                for code in itertools.product("01?",repeat=len(docs)):
                    j=dict(zip(docs,code))
                    unknown=[d for d in docs if j[d]=="?"]
                    cases=set()
                    for values in itertools.product("01",repeat=len(unknown)):
                        y={**j,**dict(zip(unknown,values))}
                        before=any(y[d]=="1" for d in a)
                        after=any(y[d]=="1" for d in b)
                        cases.add((int(before),int(after)))
                    yield a,b,j,cases


class TestReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups=parse((ROOT/"results/screen.csv").read_text())

    def test_all_small(self):
        total=0
        for a,b,j,out in exhaustive():
            r=assess(a,b,j)
            expected={("neither","gain","loss","both")[2*x+y] for x,y in out}
            self.assertEqual(set(r["outcomes"]),expected)
            shifts={y-x for x,y in out}
            self.assertEqual((r["low"],r["high"]),(min(shifts),max(shifts)))
            self.assertEqual(len(shifts)==1,r["next_article"] is None)
            for ix,key in enumerate(["before","after"]):
                self.assertEqual(r[key],[min(p[ix] for p in out),max(p[ix] for p in out)])
            if r["next_article"] is not None:
                self.assertEqual(j[r["next_article"]],"?")
                children=[assess(a,b,{**j,r["next_article"]:s}) for s in "01"]
                self.assertEqual({k for z in children for k in z["outcomes"]},expected)
            total+=1
        self.assertGreater(total,2000)

    def test_same_unknown(self):
        s=assess(["a","b"],["b","a"],{"a":"?","b":"?"})
        self.assertEqual(s["outcomes"],["both","neither"])
        self.assertEqual(s["next_article"],None)

    def test_two_acceptable(self):
        s=assess(["a","b"],["b","c"],{"a":"1","b":"0","c":"1"})
        self.assertEqual(s["outcomes"],["both"])

    def test_review_shared_after_one_distinct_helpful(self):
        s=assess(["a","b"],["b","c"],{"a":"1","b":"?","c":"0"})
        self.assertEqual(s["next_article"],"b")
        self.assertEqual([s["low"],s["high"]],[-1,0])

    def test_missing_data(self):
        for value in ["",HEADER,HEADER+"\n","a,b,c,d,e\n"+SAMPLE]:
            with self.assertRaises(ValueError):parse(value)

    def test_invalid_records(self):
        for s in ["q,b,1,2,0","q,a,1,-,1","q,a,-,-,?","q,a,0,1,?","q,a,2,1,?",
                  "q,a,1,1,-","q,a,1,1,","q,a,1.0,1,?","q,a,01,1,?",'"q",a,1,1,1',
                  "q,a,1,1,1\nq,a,2,2,0","q,a,1,1,1\nq,b,1,2,?","q,a,1,1,1\nq,b,2,1,?",
                  "q,a,1,1,1\n\n","@x,a,1,1,1","q,+d,1,1,0","q,a,1,1,1\r","é,d,1,1,0",
                  "=a,d,1,1,0","q,a,1,1,1,more","q,"+"x"*49+",1,1,0","q,a,1,1000,1",
                  "q,a,١,1,0","q, a,1,1,0","q,a,1,1,unknown"]:
            with self.subTest(s=s):
                with self.assertRaises(ValueError):parse(HEADER+"\n"+s)

    def test_unique_case_sensitive(self):
        s=HEADER+"\nq,001,1,2,0\nq,1,2,1,1\nQ,1,1,1,1"
        self.assertEqual(compare(parse(s),1)["summary"]["gains"],[1,1])

    def test_limits(self):
        for k in [0,17,1000,1.0,True,None,-1]:
            with self.assertRaises(ValueError):compare(self.groups,k)

    def test_sizes(self):
        with self.assertRaises(ValueError):parse("q"*2000001)
        with self.assertRaises(ValueError):parse(HEADER+"\n"+"\n".join(f"q{i},d,1,1,1"for i in range(10001)))

    def test_different_candidates_and_bom(self):
        s=("\ufeff"+HEADER+"\n"+SAMPLE).replace("\n","\r\n")
        self.assertEqual(compare(parse(s),2)["summary"]["losses"],[0,1])
        self.assertEqual(compare(parse(s),1)["summary"]["change"],[-1,0])

    def test_worked_bounds(self):
        result=compare(self.groups,3)
        self.assertEqual(result["summary"]["change"],[-6,9])
        self.assertEqual(result["summary"]["independent_subtraction"],[-18,21])
        self.assertEqual(result["summary"]["unresolved"],10)
        self.assertEqual(result["cases"]["q035"]["low"],0)
        self.assertEqual(result["cases"]["q095"]["next_article"],"fa-1B")

    def test_prior_replay(self):
        truth={q:next(d for d,row in g.items()if row[2]=="1")for q,g in self.groups.items()}
        start,rows=simulate(self.groups,3,"prior",truth)
        self.assertEqual((start["unknown_pairs"],start["decisions"]),(18,6))
        self.assertEqual((start["paired_min"],start["paired_max"]),(3,9))
        self.assertEqual(next(x for x in rows if x["query_id"]=="q095")["consulted"],"fa-1B=0")

    def test_labeled_results(self):
        complete=parse((ROOT/"results/screen-complete.csv").read_text())
        stats=compare(complete,3)["summary"]
        self.assertEqual(stats["change"],[3,3])
        self.assertEqual(stats["losses"],[1,1])
        self.assertEqual(stats["gains"],[4,4])

    def test_prior_loss_queue(self):
        prior=parse((ROOT/"results/screen-prior-three.csv").read_text())
        pending=queue(compare(prior,3))
        self.assertEqual([v['query_id']for v in pending if v['priority']=='check_possible_loss'],['q095'])
        self.assertEqual(len(pending),6)
        self.assertEqual((pending[0]['query_id'],pending[0]['next_article']),('q095','fa-1B'))
        for choice,expected in [('0',[1,1]),('1',[0,0])]:
            a,b,_=prior['q095']['fa-1B']
            prior['q095']['fa-1B']=(a,b,choice)
            self.assertEqual(compare(prior,3)['summary']['losses'],expected)

    def test_confirmed_loss_in_queue(self):
        complete=parse((ROOT/"results/screen-complete.csv").read_text())
        todo=queue(compare(complete,3))
        self.assertEqual(len(todo),1)
        self.assertEqual((todo[0]['priority'],todo[0]['next_article']),('confirmed_loss',''))

    def test_no_false_resolution(self):
        demo=parse((ROOT/"examples/compare.csv").read_text())
        pending=queue(compare(demo,2))
        self.assertEqual([(v['query_id'],v['priority'])for v in pending],[('q1','check_possible_loss')])
        self.assertEqual(compare(demo,2)['summary']['change'],[0,1])


if __name__=="__main__":unittest.main()
