"""Reproduce the two-baseline comparison from the saved model outputs, offline."""
from collections import Counter
import csv
from functools import lru_cache
import hashlib
from itertools import product
from pathlib import Path
import sys

from compare_repair import audit, load
from data.corpus import IDS, LANGUAGES, load_vectors, matrix, read_texts
from study import csv_file

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "sample"
TRIALS = ROOT / "results" / "repairs.csv"
SOURCE = "4216a3d731d0826c19fe87c5a95cab7b67c787fbd04fd318f621019714820ad2"


def replay():
    raw = TRIALS.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE
    trials = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    books = read_texts()
    vectors = load_vectors(books)
    scores = {l: matrix(books[l], vectors, "model") for l in LANGUAGES}
    questions = {f"{l}-{v}-{t}": (l, v, t) for l, v, t in product(LANGUAGES, (1, 2, 3), IDS)}
    targets = {key: t for key, (l, v, t) in questions.items()}
    manifest = load(SAMPLE / "manifest.csv", ["case", "language", "expected"])
    assert manifest == {key: [l, t] for key, (l, v, t) in questions.items()}

    @lru_cache(maxsize=None)
    def top(menu):
        answers = {}
        for case, (lang, version, topic) in questions.items():
            marks = scores[lang]
            options = []
            for page in IDS:
                levels = (-1, 0) if page in menu else (-1,)
                score = max(marks[(topic, version), (page, level)] for level in levels)
                options.append((score, page))
            options.sort(reverse=True)
            assert options[0][0] != options[1][0], "Revisit the tie policy"
            answers[case] = options[0][1]
        return answers

    examples, decisions = {}, []
    groups = Counter()
    for line, row in enumerate(trials, 2):
        menu = tuple(row["start"].split())
        added = menu + (row["first"],)
        extra = added + (row["second"],)
        groups[added] += 1
        a, b, c = top(menu), top(added), top(extra)
        result = audit(targets, a, b, c)
        assert result["correct"] == [int(row[k]) for k in ("base", "one", "two")]
        assert result["original_losses_recovered"] == row["recovered_cases"].split()
        assert result["original_losses_still_open"] == row["remaining_losses"].split()
        assert result["first_correct_on_candidate"] == row["other_fixes"].split()
        given_up = result["new_gains_lost"] + result["lost_after_two_successes"]
        assert sorted(given_up) == row["given_up"].split()
        previous, both = result["retained_previous_run"], result["retained_both_runs"]
        assert previous == (not given_up) and both == bool(int(row["safe_on_sample"]))
        decisions.append(dict(source_line=line, prior_edit_kept=int(previous),
                              both_kept=int(both), unresolved=len(result["original_losses_still_open"]),
                              gains_lost=len(result["new_gains_lost"]),
                              shared_lost=len(result["lost_after_two_successes"])))
        if row["start"] == "2A 2B 3A 3B 6A 6B 7A 7B" and row["first"] == "1B":
            if row["second"] in ("1A", "5B"):
                name = {"1A": "card", "5B": "dropoff"}[row["second"]]
                examples[name] = csv_file([dict(case=k, result=v) for k, v in c.items()])
                for filename, answers in (("before", a), ("after", b)):
                    expected = load(SAMPLE / (filename + ".csv"), ["case", "result"])
                    assert expected == {k: [v] for k, v in answers.items()}
    assert len(groups) == 19 and set(groups.values()) == {7}
    assert set(examples) == {"dropoff", "card"}
    return decisions, examples


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 1:
        sys.exit("Run python3 -B replay_repairs.py without extra flags")
    rows, files = replay()
    assert (ROOT / "results" / "retention.csv").read_bytes() == csv_file(rows)
    for name, body in files.items():
        assert (SAMPLE / (name + ".csv")).read_bytes() == body
    for field in ("prior_edit_kept", "both_kept"):
        print(field, sum(row[field] for row in rows), "of", len(rows))
