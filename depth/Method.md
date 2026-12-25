# Reproduce the search comparison

[Overview](README.md) · [Design fixed before computing the deeper ranks](Design.md) · [Citation](Cite.md)

## A two-minute check

From the extracted directory, run the following with Python 3.12 or later. The primary study uses the standard library and saved vectors. It does not download a model or contact a service.

~~~sh
python3 -B compare_runs.py --depth 3
python3 -B compare_runs.py --depth 1
python3 -B compare_runs.py --depth 4
python3 -B -m unittest -v test_depth
~~~

At three, expect 123 before and 126 after. There are 122 retained hits, four gains, one loss and 17 misses in both lists. The loss is q095, the Persian question about a cracked cup. The intended answer fa-6B moved from rank three to four. Find it in the [case table](results/screen/cases.csv) and the paired [before](results/screen/before.run) and [after](results/screen/after.run) files. The cash article’s score became 0.39021645. The damaged-item article retained its 0.28781980 score.

## Run the analysis

The generation command replaces the files under results in this copy. Use a fresh extraction to preserve any personal edits. Keep Python assertions enabled.

~~~sh
python3 -B generate.py
python3 -B -m unittest -v test_depth
~~~

The [source manifest](source/manifest.json) identifies the exact [original GitHub revision](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/159caa2e71f41a87a3132fd95fa5291f6cdc716d). The original Questions.tsv and Topics.tsv supply the 240 phrases and titles. The vector file contains 384 little-endian doubles per text in sorted unique string order. The [runtime](source/data/Runtime.json) and [model record](source/data/Inputs.json) document how the original vectors were obtained. No model weights are bundled.

Each language has 16 articles and 48 held-out questions. A starting index includes all titles and eight additional examples. Each of 326 starting indexes admits eight one-article changes. The same new article receives an example in each language. Version zero supplies the indexed examples. Versions one, two and three serve as test questions.

The score is the larger of the rounded cosine similarities to the article’s title and its indexed example, if present. Values are rounded to eight decimal places. The program ranks all 16 articles in the query language and rejects tied scores. It checks the original first-place counts, fixes, losses, switches between incorrect answers and cross-language overlaps for every edit.

A hit means the intended article appears within the selected limit. For an article that did not change, only one competing article can overtake it. Its rank can decline by at most one. This property depends on changing one article at a time while all other scores stay fixed.

## Inspect the results

- [48 summaries](results/depths.csv) cover 16 display limits and three nested groups. **every_edit** includes all 2,608 edits. **all_languages_up** includes 295 edits improving first place in every language. **all_up_none_lost** includes the 276 that also retained every original first-place hit.
- In [all edits](results/all-edits.csv), category means the most restrictive group that an edit qualifies for. The edit ID is its one-based row number in the original data, excluding the header.
- The [352 losses](results/lost-at-three.csv) count one question in one qualifying edit. Six distinct questions recur. The same question can appear under many starting indexes.
- The [four exports](results/examples.csv) include screen, the example chosen here, plus atm, pickup and delivery from the earlier study. Each folder has two catalogues, two runs and a case table with intended articles and scores.
- [Queries](results/queries.tsv) contain no answer labels. To test another ranking method, use only these queries and the matching before.tsv or after.tsv catalogue in one example directory. Restrict candidates to the query language. Keep [answers.qrels](results/answers.qrels) and the case records out of retrieval. These public examples cannot serve as a blind benchmark.

## Compare other ranked lists

~~~sh
python3 -B compare_runs.py --answers results/answers.qrels --before results/pickup/before.run --after results/pickup/after.run --depth 3
~~~

Use UTF-8 text with whitespace-separated fields and no header. The checker accepts a strict subset of TREC-style files. Use one positive judgment per question and a separate run file for each version.

~~~text
q095 0 fa-6B 1
~~~

~~~text
q095 Q0 fa-6A 1 0.59062995 screen_before
q095 Q0 fa-1A 2 0.39049136 screen_before
q095 Q0 fa-6B 3 0.28781980 screen_before
~~~

These snippets illustrate the columns. The run excerpt shows just three rows of a 16-article list. Supply one consistent run name per file, consecutive positive ranks from one and strictly decreasing scores. The two files and the answer list must have exactly the same query IDs. Do not put a customer's messages or names in these identifiers.

By default each query must have the same candidate IDs on both sides and include its intended article. This checks agreement between supplied lists. It cannot detect a candidate omitted from both lists. The bundled tests also verify the complete 16-article lists against the catalogue.

Use **--prefix** only when you have reliable ranked prefixes. Each query must still include at least as many results as the selected depth. A null rank means the intended answer was absent from the supplied prefix. Do not infer its exact lower rank. Multiple relevant articles, graded judgments, ambiguous ties and zero-result queries need a different protocol.

## Optional calculation with NumPy

With NumPy already available, run the following.

~~~sh
python3 -B verify_numpy.py
~~~

The second calculation normalizes all vectors together, uses matrix multiplication, and determines each intended rank by counting strictly higher scores. It checks all 18,432 exported scores and positions, all 48 summaries and the individual losses. This is a separate calculation on the same inputs. There was no independent reviewer.

The following wording check was added after the primary comparison. Each row chooses a different question version for indexing, leaving the other three for testing. Both the index and the held-out wording change.

| Indexed version | Qualifying edits | With at least one loss at three | Distinct questions lost | Total hits fell |
| --- | ---: | ---: | ---: | ---: |
| 0 | 276 | 232 | 6 | 32 |
| 1 | 83 | 83 | 8 | 19 |
| 2 | 0 | — | — | — |
| 3 | 84 | 84 | 7 | 19 |

No edit qualified for version two. There is no denominator for a loss rate in that row. All versions share topics and examples, so pooling these counts would overstate the amount of independent evidence.
