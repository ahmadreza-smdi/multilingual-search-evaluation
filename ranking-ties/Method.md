# How to compare a search ranking with a rounded export

[Study](README.md) · [فارسی](fa.md) · [العربية](ar.md) · [Cite](Cite.md)

## TREC run comparison for search regression testing

[audit.py](audit.py) compares two result lists at the screen limit. A query succeeds when a known positive article is visible (Success@k). A loss changes that status from yes to no. Gaining an answer on another query cannot cancel a loss. If you have several relevant articles, replacing one with another preserves success. The test will miss changes in relevance grade or order within the screen.

Use three UTF-8 text files, one judgment or result per line. Separate the fields with spaces or tabs. Use opaque printable ASCII identifiers without spaces, at most 160 characters per field. The checker reads local files and writes JSON to standard output. Use anonymous IDs, keep the mapping private and check the report before sharing. Only run it on files of a size you can hold in memory.

- The answer file uses four columns. For example, `q108 0 fa-1A 1`. Every query needs at least one positive integer judgment. Multiple positives are allowed. A zero, negative or absent grade gives no credit. A missing judgment does not prove a result irrelevant. For incomplete judgments, [review unknowns first](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/review-judgments-v1.0.0/judgments).
- Each run uses six columns. For example, `q108 Q0 fa-1A 4 0.24857068 edit1600_after`. Use a single run name per file. Scores may be signed decimals with a short exponent. Ranks must be consecutive positive integers starting at one for each query. Include at least k + 1 results. Prefer the whole candidate list. No repeated query-document pairs within any file. The three query sets must agree.
- The served order comes from the rank column. Confirm that it records what people saw. Both alternative orders sort by rounded score from highest to lowest, then by ASCII document ID, either ascending or descending. With ascending IDs, 10 precedes 2. Use the same ID policy for both lists. Decimal rounding is nearest with exact halves going to even. The default is two decimal places. The supported range is zero to twelve.

These are a strict subset and a separate comparison procedure. NIST documents [the run format](https://github.com/usnistgov/trec_eval/blob/main/get_trec_results.c), [qrels](https://github.com/usnistgov/trec_eval/blob/main/get_qrels.c) and [Success at a cutoff](https://github.com/usnistgov/trec_eval/blob/main/m_success.c). Its [result processing](https://github.com/usnistgov/trec_eval/blob/main/form_res_rels.c) sorts by score and resolves ties by document ID. The supplied rank here is an explicit reference. This tool does not reproduce trec_eval.

~~~sh
python3 -B study.py --edit 1600 --out trial
python3 -B audit.py --qrels trial/answers.qrels --before trial/before.run --after trial/after.run --k 3 --places 2
~~~

Use a new output directory for each example. The report lists lost and gained query IDs for served, asc and desc. An order flags the edit if its loss list is nonempty. The different_before and different_after arrays compare the hit IDs on each side with the corresponding supplied order. Either difference sets changed, even when both orders agree on whether to flag. Add `--fail-on-change` to return 1 for that difference. Ordinary success returns 0. Invalid input returns 2.

Check score_increases before attributing changes to rounding. A business rule or a prior re-ranking stage could have changed the supplied order. raw_boundary_ties and rounded_boundary_ties identify equal scores spanning positions k and k + 1 in score order. tie_at_export_end warns that a rounded tie at the cutoff extends to the last supplied score. The tool cannot see omitted candidates. Two ID rules do not cover every tie order. Even agreement between them cannot certify a release.

## Reproduce the 36 comparisons

~~~sh
python3 -B study.py
python3 -B -m unittest discover -v
~~~

The first command recomputes [summary.csv](summary.csv) and [losses.csv](losses.csv) without overwriting them. The second runs parser, ranking, example and error tests. Use Python 3.10 or later with the standard library. The [interactive reader](index.html) contains the summary and four worked comparisons. It does not read your files.

1. [The earlier study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/display-depth-v1.0.0/depth) used one quantized multilingual MiniLM model. [Its input function](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/display-depth-v1.0.0/depth/generate.py) reads saved vectors, takes dot products and rounds to eight decimals. [scores.csv](scores.csv) records the title and example score for each of 144 fictional questions against 16 articles in the question language. Each question has one intended article. The zero-padded query IDs map to [question text](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/display-depth-v1.0.0/depth/results/queries.tsv).
2. [edits.csv](edits.csv) selects the index, added article and gains and losses at 1, 3 and 5 from [all edits](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/display-depth-v1.0.0/depth/results/all-edits.csv). Each of 326 indexes starts with eight examples and has eight possible additions. Every article always has its title. If an example is available the higher score wins. Adding an example to an article changes its eligibility for that maximum in all three languages.
3. [study.py](study.py) reuses the 1,910 distinct indexes. It compares all 2,608 before and after pairs. The eight-place gains and losses must agree with the source at all three limits. Round the stored scores to 1, 2, 3, 4, 6 or 8 places and compare both ID policies at each limit. Run files for an individual edit retain eight places. No fresh model call is made.
4. The primary comparison uses three slots and two decimals. In losses.csv each column after add contains the space-separated query IDs that lost a hit. A blank means none. Compare each export with reference. Removed and added flags are mutually exclusive. Their sum counts different decisions. Changed loss sets also include edits flagged by both orders with different lost queries. Distinct loss queries count the union of per-edit differences in membership. The last column of summary.csv counts distinct articles receiving an example among edits with changed loss sets.

The earlier results were known. The examples were selected after the comparison. The starting indexes and questions repeat, so the counts cannot estimate the likelihood of a failure on another system. Three languages in one constructed catalogue do not establish comparative language quality. No live traffic, observed customer harm or independent human review contributed to the figures.
