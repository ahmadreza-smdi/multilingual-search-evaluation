"""List known losses and unresolved questions from a local CSV, with possible losses first."""
import argparse
import csv
import sys
from pathlib import Path
from result_review import MAX_BYTES, parse, compare

FIELDS = ["query_id", "limit", "priority", "possible_outcomes", "next_article"]


def queue(result):
    todo=[]
    for q, case in result["cases"].items():
        outcomes=case["outcomes"]
        if outcomes==["loss"]:
            action="confirmed_loss"
        elif "loss" in outcomes:
            action="check_possible_loss"
        elif case["next_article"] is not None:
            action="check_possible_gain"
        else:
            continue
        todo.append(dict(query_id=q,limit=result["summary"]["limit"],priority=action,
                         possible_outcomes="|".join(outcomes),next_article=case["next_article"] or ""))
    order=["confirmed_loss","check_possible_loss","check_possible_gain"]
    return sorted(todo,key=lambda t:(order.index(t["priority"]),t["query_id"]))


def write(stream, result):
    writer=csv.DictWriter(stream,fieldnames=FIELDS,lineterminator="\n")
    writer.writeheader()
    writer.writerows(queue(result))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv",type=Path)
    ap.add_argument("--limit",type=int,default=3)
    args=ap.parse_args()
    try:
        with args.csv.open("rb") as f:
            data=f.read(MAX_BYTES+1).decode("utf-8")
        write(sys.stdout, compare(parse(data),args.limit))
    except (ValueError,OSError) as err:
        ap.error(str(err))
