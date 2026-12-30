# Audit a search regression with MRR and Recall

[Result](README.md) · [فارسی](fa.md) · [العربية](ar.md) · [Ahmadreza Samadi](https://a-samadi.com/about.html)

## Compare two TREC runs in Python

Use an unchanged set of anonymous queries and judged documents. Keep the ranking each user would actually see. Do not send customer text to this repository. [compare_mrr.py](compare_mrr.py) reads local files, prints JSON and needs only the Python 3.10+ standard library.

From the `metrics` folder, run

~~~sh
python3 -B compare_mrr.py results/answers.qrels results/edit65-before.run results/edit65-after.run --k 3
python3 -B compare_mrr.py results/answers.qrels results/edit71-before.run results/edit71-after.run --k 3
~~~

Both changes improve both scores. The first loses `q073` and the second has an empty loss list. Replace the three paths with your own files. The checker accepts a strict subset of the [TREC judgments](https://github.com/usnistgov/trec_eval/blob/main/get_qrels.c) and [run](https://github.com/usnistgov/trec_eval/blob/main/get_trec_results.c) formats.

- Use UTF-8 with one record per line, whitespace between fields and no header. Blank lines are ignored. Use case-sensitive ASCII codes starting with a letter or digit, then letters, digits, dot, colon, underscore or hyphen. Maximum 160 characters per field.
- Judgments use `query 0 document integer_grade`. For example, `q073 0 fa-4A 1`. Every query needs at least one positive. A grade above zero means relevant. A zero, negative or absent grade earns no credit. The grade allows up to nine digits. A query-document pair must be unique within its file.
- Results use `query Q0 document rank score run_name`. A valid fictional row is `q073 Q0 fa-4A 3 0.6 old`. Use a single run name in each file. Scores must be finite decimals, optionally with a signed exponent of up to three digits. Provide consecutive, unique ranks from one through at least k, using up to nine digits and no leading zeros. Choose k between 1 and 1,000. The default is three. Each run must cover exactly the judged queries.
- **The rank column controls the comparison.** Physical line order does not matter. The checker reports query IDs with a tie or an increasing score at a later rank under `non_decreasing_score_steps`. A library that sorts by score may see a different order. Check the original list before interpreting those cases.
- A legitimately short result list needs a separate analysis. Do not pad it with invented documents. The checker cannot establish that the labels are complete or the query meaning and document versions stayed fixed.

## Read the report

MRR@k is the mean across queries of the reciprocal rank of the first known positive within k. No hit gives zero. Recall@k averages each query’s fraction of **all** its known positives present in k. We compare exact fractions, provide decimal approximations and weight each query equally. See the [ir_measures definitions of RR and R](https://ir-measur.es/en/latest/measures.html).

`lost_all` lists queries that had a visible positive and now have none. `gained_first` lists the reverse transition from zero to at least one hit, even at rank three. `lost_any` includes partial losses and replacements. For each changed positive set or rank, `changed` reports the two document-to-rank mappings and which positives left or entered. Negative-only reshuffles do not appear.

For example, suppose both A and B are relevant. The old top two contain A then B. The new list contains B then C. MRR stays at 1. Recall falls from 1 to ½. The query appears in `lost_any` and keeps a visible result.

A valid report normally exits 0. Set `--fail-on empty` to exit 1 if any query loses its last visible positive. Set `--fail-on removed` to exit 1 on any missing previous positive. Invalid input exits 2. Use a flag to start a review according to your requirements. A passing test alone cannot establish that a search service is ready.

## Reproduce the study

1. Extract the [complete package](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-metrics-v1.0.0/Samadi-Search-Metrics-1.0.zip) or check out the [versioned project](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/search-metrics-v1.0.0). Both include the six source tables, with LF line endings, alongside the `metrics` folder.
2. Run the following in `metrics`. Choose a new directory for the second command.

~~~sh
python3 -B test_metrics.py
python3 -B replay.py reproduced
~~~

3. Compare the output to [results](results/). The optional [verify_ir.py](verify_ir.py) requires a separate environment with ir-measures 0.4.3 and pytrec-eval-terrier 0.5.11. Run `python3 -B verify_ir.py` there. It compares all 60 aggregate and 8,640 per-query values in the six exports at depths one through five with tolerance 1e-12. These exports have strictly decreasing scores.

### Inputs and scope

[Source revision](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/a1401a1f925080904dd6e63408d4aef6127117ff) · [Original experiment](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/a1401a1f925080904dd6e63408d4aef6127117ff/METHOD.md) · [Score construction](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/a1401a1f925080904dd6e63408d4aef6127117ff/ranking-ties/Method.md)

Each edit starts with 16 indexed titles, eight of them with an example, then adds a phrase to one more article in each language. The 48 questions in each language have one assigned target each. We use the stored eight-decimal similarities from one multilingual MiniLM model. For an article with an example, take the larger of title and example scores. Order by descending score. No ties occur. The replay checks every aggregate gain and loss against the earlier display-depth data.

The primary display limit is three. For every edit, check strict improvement in both scores over all 144 queries, then separately require both to improve in every language. Count edits with at least one lost hit, loss events and distinct affected IDs within each group. At three, the stricter group contains 15 loss events across `q108` (6), `q060` (6) and `q043` (3). There are no qualifying edits under this rule at four or five. No risk ratio can be estimated for an empty group. At one both measures coincide here.

The comparison rules were recorded locally after earlier search results were known and before counting these paired metrics. Among qualifying edits in all languages, edit 2442 is the first by ID with the most losses. For an exploratory second example, group pooled improvements by starting index and counts of targets at ranks one, two and three before and after. Keep groups containing both a loss and a loss-free edit. Take the lowest ID on each side and show the first pair ordered by the losing ID. These selected examples reflect repeated fictional questions. No customers, time or financial impact were measured.

### Files to cite

- [edits.csv](results/edits.csv) gives every comparison at three. Divide the two RR totals by 8,640 (60 × 144) for MRR and the visible counts by 144 for Recall.
- [cutoffs.csv](results/cutoffs.csv) compares display limits. [matched.csv](results/matched.csv) lists six paired examples. Its two triplets are rank counts.
- [panels.csv](results/panels.csv) reports MRR in sixths for the three chosen edits. Divide by six times the group size. [questions.csv](results/questions.csv) includes all 432 question comparisons. Each edit also has both six-column runs and shares one [judgment file](results/answers.qrels).
- Cite Ahmadreza Samadi (2026), *Can MRR and Recall improve while customers lose answers?*, v1.0.0. Include the display limit, grouping rule and edit or query IDs you used. [RIS](citation.ris) · [BibTeX](citation.bib) · [CSL JSON](citation.csl.json)

AI assisted with the examples, code, analysis, writing and translations. There has been no independent assessment of the labels, translations or results.
