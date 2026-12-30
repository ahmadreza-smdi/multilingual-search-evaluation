"""Optional parity check with ir_measures 0.4.3. See METHOD.md."""

import math
from pathlib import Path

import ir_measures as ir
from compare_mrr import compare, judgments, measure, ranked

DATA = Path(__file__).resolve().parent / "results"


def verify():
    answers = DATA / "answers.qrels"
    gold = judgments(answers)
    qrels = list(ir.read_trec_qrels(str(answers)))
    cases = totals = 0
    for edit in (2442, 65, 71):
        files = [DATA / f"edit{edit}-{when}.run" for when in ("before", "after")]
        for k in range(1, 6):
            check = compare(answers, *files, k)
            for path, which in zip(files, ("before", "after"), strict=True):
                run, warnings = ranked(path, gold, k)
                if warnings:
                    raise ValueError(
                        "Check the score order before comparing with ir_measures"
                    )
                scored = list(ir.read_trec_run(str(path)))
                rr, recall = ir.RR @ k, ir.R @ k
                evaluator = ir.evaluator([rr, recall], qrels)
                aggregates = evaluator.calc_aggregate(scored)
                for key, metric in (("mrr", rr), ("recall", recall)):
                    if not math.isclose(
                        check[key][which], aggregates[metric], rel_tol=0, abs_tol=1e-12
                    ):
                        raise ValueError((path, k, key))
                    totals += 1
                seen = set()
                for row in evaluator.iter_calc(scored):
                    qid = row.query_id
                    seen.add((qid, row.measure))
                    _, x, y = measure(gold[qid], run[qid], k)
                    if not math.isclose(
                        row.value,
                        float({rr: x, recall: y}[row.measure]),
                        rel_tol=0,
                        abs_tol=1e-12,
                    ):
                        raise ValueError((path, k, row))
                    cases += 1
                if len(seen) != 288:
                    raise ValueError("Expected 144 queries and two measures")
    if (totals, cases) != (60, 8640):
        raise ValueError("Incomplete verification")
    print(
        f"Matched {totals} aggregate and {cases} per-query values in six rankings at five depths."
    )


if __name__ == "__main__":
    verify()
