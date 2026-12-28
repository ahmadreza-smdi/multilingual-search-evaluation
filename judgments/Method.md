# Paired evaluation with incomplete relevance judgments

Ahmadreza Samadi · December 2026

## Scope

Use the same set of questions, the same display limit and the same test of usefulness in both runs. A useful screen shows at least one accepted article. A gain means only the new screen helps. A loss means only the previous screen helps. The other two outcomes have zero change. This is binary success at a cutoff, sometimes called hit rate when divided by the number of questions. It does not count the fraction of all relevant documents retrieved.

One judgment belongs to one question and one article. A shared article retains the same judgment when it moves. Assign a new ID to changed content. A different question can have a different judgment for the same article. No other constraints link the unknown decisions. If one judgment implies others, these bounds may be wider than necessary.

## Exact bounds

Let A and B be the old and new visible sets for one question. Mark each pair useful, unsuitable or unknown.

- Both screens can miss if neither has a known useful article.
- Both can help if each contains at least one useful or unknown article. Accepting every unknown witnesses this possibility.
- A loss is possible if B has no known useful article and A has a known useful article or an unknown article outside B. Reject every unknown in B and, if needed, accept one in A outside B.
- Reverse A and B to test for a gain.

The conditions are necessary because a shared useful article helps both sides. They are sufficient by the assignments described. The browser implementation checks the outcomes with no unknowns accepted, one accepted at a time and all accepted. These witness each possible outcome. The Python checker works from the set conditions.

Map losses to −1, gains to +1 and both remaining outcomes to zero. Add the minimum for every question for the lower bound, and the maxima for the upper bound. Assignments for different questions can be chosen independently. The two endpoints are attainable separately. The table does not claim that all extrema across columns can occur together. These are counts under possible assignments, without probabilities.

Subtracting the smallest possible old count from the largest possible new count can combine contradictory assignments to a shared article. For the initial answer-key-only example, separate subtraction gives −18 to +21. Pairing the screens gives −6 to +9. For q035, both screens show the same three articles. Whether they help remains unknown. Their net change must be zero.

## Review order

For each unresolved question check an unknown old-only item first when the old screen has no known useful item, then a new-only item under the corresponding condition. Use display order within a group. Check shared items next in old display order. Recompute after each decision. Stop when the direction is determined, even if the possibilities still include both useful and neither useful. The policy does not minimize cost. A team that needs exact absolute totals must judge the remaining ambiguous screens separately.

The main simulation always accepts the original target and treats other articles as unknown until consulted, except for the labels revealed in the selected starting condition. In the prior condition, the old list's non-target articles have already been judged unsuitable. The extra no-judgment condition hides even the target. Each simulated decision follows the original one-answer rule. Real users may accept multiple articles.

The [review queue](review_queue.py) sorts confirmed losses first, then possible losses, then questions with a possible gain and no possible loss. A blank next article for a confirmed loss means the supplied labels already establish the loss. Recompute after changing a label. The list offers one next article per unresolved question. A single decision may lead to a further question. No unresolved row for a given question means the direction is settled, even when some shared items have no labels.

The alternative-decision analysis follows each possible yes or no branch at three results and reports the shortest and longest paths per question, then sums them. It separately enumerates all assignments to check the possible changes. It uses the same questions and models as the main replay. The 192 rows are four examples multiplied by 16 display limits and three starting conditions. Repeated rows do not represent independent trials.

## CSV format

Use this exact header in an unquoted UTF-8 file.

~~~text
query_id,article_id,before,after,judgment
~~~

- Provide one row per distinct question–article pair present in either supplied prefix. Include every question on both sides. Questions missing from both sides cannot be detected, so check the roster upstream.
- Case-sensitive ASCII IDs start with a letter or digit. Subsequent characters may also include periods, underscores and hyphens. Maximum length is 48. Preserve leading zeros when importing into a spreadsheet.
- A rank is an integer from 1 to 999, without leading zeros. A dash indicates an article absent from that supplied prefix. A missing rank is not a numeric rank below the cutoff. Each side must have unique consecutive positions starting at one and reach the chosen display limit. Supply the actual displayed order if scores tie.
- Use 1 for useful, 0 for unsuitable, and ? for unknown. Empty labels, quoted fields, blank lines, repeated pairs, invalid UTF-8 files and gaps are rejected. The limit is 10,000 data rows and 2,000,000 bytes. An optional UTF-8 BOM and LF or CRLF endings are supported. Avoid names, ticket text, customer identifiers and confidential data.
- Results are descriptive. The tool cannot check the correctness of IDs or labels, the quality of an article, the completeness of the supplied roster or the meaning of a click.

## Reproduce locally

Use Python 3.9 or later with the standard library. Run these commands from the extracted folder. The first three need no external files.

~~~sh
python3 -B result_review.py examples/compare.csv --limit 2
python3 -B review_queue.py results/screen-prior-three.csv --limit 3
python3 -B -m unittest -v test_review
~~~

The queue command uses the answer key and old top-three judgments. The saved data keeps those judgments even if a different limit is used. In the small example, q1 might lose a match, q2 has the same two unknown articles in reverse order, q3 has two useful articles and q4 gains one. Net change is between zero and one. To regenerate the experiment, supply the exact [original ZIP](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/display-depth-v1.0.0/Samadi-Search-Depth.zip) locally. The commands do not fetch it. Choose unused output names.

~~~sh
python3 -B replay.py Samadi-Search-Depth.zip reproduced
python3 -B sensitivity.py Samadi-Search-Depth.zip alternative-decisions.csv
python3 -B result_review.py results/screen.csv --limit 3
~~~

The pinned SHA-256 is ca5f9559fe0032b5776e0fae3d1c9a941491b3e71b6f5e95ebcc32f6994851a8. The replay uses the question IDs and relevance key in results/answers.qrels and the displayed ranks in each example's before.run and after.run. It uses no embeddings or API. The three screen CSV files include all 16 entries per list. The decision files record the top three only. Each consulted entry shows the article ID and the assigned value. Skipped IDs are still unknown. To rebuild the standalone page from the bundled sources, run python3 -B build.py in a separate working copy. It replaces the generated HTML there.
