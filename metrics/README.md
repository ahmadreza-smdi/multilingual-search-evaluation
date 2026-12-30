# Can MRR and Recall improve while customers lose answers?

[Ahmadreza Samadi](https://a-samadi.com/about.html) · [فارسی](fa.md) · [العربية](ar.md) · [Cite](citation.ris)

**Yes. In a fictional help centre, 126 of 144 questions showed the right article in the first three results. Two different edits both raised that count to 127. Both raised mean reciprocal rank from 0.7118 to 0.7176. Only one pushed the answer to a Persian request to cancel a viewing off the screen.**

[Try the offline exercise](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-metrics-v1.0.0/Samadi-Search-Scores-en.html) · [Download the data and Python checker](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-metrics-v1.0.0/Samadi-Search-Metrics-1.0.zip) · [See the questions](results/questions.csv)

## Would you ship the floor area update?

A customer wrote “دیگه نمی‌خوام اون خونه رو ببینم، اسممو از فهرست بازدید بردارید” (I no longer want to see that home. Take my name off the viewing list). The cancellation article was third on a three-result screen.

- **Edit 65** added a floor area example. Two Arabic questions found their answers. The cancellation article for `q073` fell to fourth.
- **Edit 71** added a microphone example. A Persian caller who could not be heard on video gained an answer. Every previous top-three hit survived.

Even the counts at each rank match. Both started at 81 first, 39 second and 6 third. Both ended at 82, 38 and 7. A team that must preserve every earlier hit can distinguish the edits by checking the [question IDs](results/questions.csv). There are [six such matched groups](results/matched.csv) with the same starting index and identical top-three counts.

## Would separate language scores catch it?

In edit 2442, an example about cash retained by an ATM moved five answers into view. Two answers went from third to fourth. One customer had a card stuck in an ATM (`q108`, Persian). The other received a broken plate (`q043`, Arabic).

| 48 questions in each language | MRR@3 before → after | Visible targets before → after | Gained | Lost |
|---|---:|---:|---:|---:|
| English | 0.7674 → 0.7882 | 45 → 46 | 1 | 0 |
| Persian | 0.6354 → 0.6424 | 40 → 41 | 2 | 1 |
| Arabic | 0.7153 → 0.7500 | 41 → 42 | 2 | 1 |

Every question has one intended article. Here Recall@3 is the share of questions that find it among three results. MRR@3 gives a first result 1, a second ½, a third ⅓ and anything lower zero, then takes the mean. [Full score table](results/panels.csv) · [Measure definitions](https://ir-measur.es/en/latest/measures.html)

## What repeated across edits?

In Ahmadreza Samadi’s follow-up on 2,608 fictional help centre edits, 904 improved both pooled scores at three. Of those, 383 lost at least one answer, across 13 distinct questions. **Only 20 improved both measures in each of the three languages. Of these, 13 lost an answer. Those losses involved just three distinct questions.**

[Every edit](results/edits.csv) · [Five display limits](results/cutoffs.csv) · [How cases were selected](METHOD.md)

These are repeated tests of one model on overlapping examples. They cannot tell us the odds of losing a real customer’s answer. AI assisted with the examples, code, translations and analysis. Labels and findings lack independent review.

## Check a supplier’s search update

Keep the query IDs, intended articles and display limit fixed. Ask for the old and new rankings. Keep one list of queries that lost an answer and another of those repaired. Test both lists after the next change.

From the extracted `metrics` directory, with Python 3.10+ and no dependencies, run

~~~sh
python3 -B compare_mrr.py results/answers.qrels results/edit2442-before.run results/edit2442-after.run --k 3
~~~

Look for `lost_all` with `q043` and `q108`. Use `--fail-on removed` to flag the loss of any known positive, even if a different positive remains visible. [Input formats, limitations and optional ir_measures verification](METHOD.md)
