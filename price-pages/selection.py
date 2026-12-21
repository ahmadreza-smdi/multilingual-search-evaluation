"""How much did ranking add? Recount the 13 filtered examples with Python 3.10+."""
import csv
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGUAGES = ("en", "fa", "ar")


def distribution(rows):
    """Exact counts for one independent uniform choice from each row."""
    outcomes = Counter({0: 1})
    for good, total in rows:
        if not (isinstance(total, int) and isinstance(good, int) and 0 <= good <= total and total > 0):
            raise ValueError("Invalid candidate counts")
        nxt = Counter()
        for hits, ways in outcomes.items():
            if good:
                nxt[hits + 1] += ways * good
            if total > good:
                nxt[hits] += ways * (total - good)
        outcomes = nxt
    return dict(sorted(outcomes.items()))


def compare(first, second, relevant, scores_a, scores_b):
    """The keys credit only original statements. No reversed claim is supported."""
    a, b = scores_a[first], scores_b[second]
    return dict(original_hit=first in relevant, same_winner=first == second,
                same_support=first == second and first in relevant,
                reversal_higher=b > a, tied=b == a,
                higher_on_same_support=first == second and first in relevant and b > a)


def summarize(pairs):
    counts = [(p["support_count"], p["candidates"]) for p in pairs]
    ways = distribution(counts)
    expected = sum((Fraction(a, b) for a, b in counts), Fraction(0))
    total = sum(ways.values())
    if not counts or expected != Fraction(sum(n * c for n, c in ways.items()), total):
        raise ValueError("Missing or inconsistent comparisons")
    return dict(pairs=len(pairs), all_support=sum(a == b for a, b in counts),
                first_id_hits=sum(p["earliest_hit"] for p in pairs),
                last_id_hits=sum(p["latest_hit"] for p in pairs),
                expected=str(expected), ways={str(k): v for k, v in ways.items()},
                all_hit_fraction=str(Fraction(ways.get(len(pairs), 0), total)),
                languages={
                    lang: {key: sum(record[lang][key] for record in pairs) for key in pairs[0][lang]}
                    for lang in LANGUAGES
                })


def analyze():
    with (HERE / "pages.csv").open(encoding="utf-8-sig", newline="") as stream:
        pages = list(csv.DictReader(stream))
    amounts = {p["page"]: set(map(int, p["cents"].split())) for p in pages}
    ids = list(amounts)
    pairs = json.loads((HERE / "pairs.json").read_text(encoding="utf-8"))
    scores = json.loads((HERE / "scores.json").read_text(encoding="utf-8"))
    if ids != [f"P{i:03}" for i in range(1, 282)] or len(pages) != 281 or len(pairs) != 13:
        raise ValueError("Unexpected page order or example count")
    result = []
    for i, pair in enumerate(pairs, 1):
        pool = [p for p in ids if set(pair["amounts_cents"]) <= amounts[p]]
        support = set(pair["pages"])
        if not support or not support.issubset(pool):
            raise ValueError(f"Missing support in pair {i}")
        row = dict(pair=i, pool=pool, supports=sorted(support),
                   support_count=len(support), candidates=len(pool),
                   earliest_hit=pool[0] in support, latest_hit=pool[-1] in support)
        for lang in LANGUAGES:
            a, b = (dict(zip(ids, scores[lang][pair[label]], strict=True))
                    for label in ("original", "reversed"))
            x, y = max(pool, key=a.get), max(pool, key=b.get)
            row[lang] = dict(compare(x, y, support, a, b))
            row[lang + "_pages"] = [x, y]
        result.append(row)
    choices = [p for p in result if p["candidates"] > p["support_count"]]
    return dict(all=summarize(result), contested=summarize(choices), details=result)


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
