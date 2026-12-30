# Multilingual search evaluation for a help centre

[Ahmadreza Samadi](https://a-samadi.com/about.html) · Business AI evaluation · [فارسی](fa.md) · [العربية](ar.md)

[Can MRR and Recall rise while a customer loses the right answer?](metrics/README.md) Yes. A Persian request to cancel a viewing fell from third to fourth. An alternative edit kept every visible answer with identical scores. [Try the comparison offline](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-metrics-v1.0.0/Samadi-Search-Scores-en.html) or [repeat the search regression test in Python](metrics/METHOD.md). You can check the mean reciprocal rank and Recall results against ir_measures.

[What if the screen shows three results?](depth/README.md) A follow-up kept all 77 first-place successes. A Persian question about a cracked cup still lost its article from the first three results.

[Which results still need human review?](judgments/README.md) In a simulation with prior judgments, six decisions were open and only one could reveal a loss. Try your own ranked lists in the offline checker.

[Can rounded search scores hide a missing answer?](ranking-ties/README.md) Re-sorting a two-decimal export changed 75 review decisions across 2,608 simulated edits with three visible results and lower IDs first. Compare ranked lists with the Python checker for TREC runs and qrels. [Which question should you review first?](https://a-samadi.com/studies/ai-multilingual-search-evaluation/#review-order)

**A customer typed “The machine swallowed my card”. Search used to show the card article. After an edit it showed the cash article, even though the English, Persian and Arabic scores all improved.**

The edit added one example to the cash article in each language. English gained two correct results and lost one. Persian did the same. Arabic gained two and lost none. The new English result even had a higher similarity score, 0.735 versus 0.614. The customer still needed the card page.

[Download the interactive example](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/v1.0.0/Samadi-Search-Review.html) · [Read all 144 results](results/atm.csv) · [Check your own exports](#check-your-own-exports) · [Methods](METHOD.md)

Open the downloaded HTML file in a browser. Choose **ATM cash** and compare the first two questions in English. Switch to **فارسی** or **العربية** to see a different set of 48 questions in the selected language. The reader runs offline. The questions are fictional. No customer records or live search service were involved.

**Can the right page expose a wrong price?** [Compare two pages showing 2 and 4 dollars](price-pages/README.md) or [try six statements offline](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/price-pages-v1.0.0/Samadi-Price-Pages.html). In this separate study, only three of 13 questions still had a wrong page to choose from after filtering.

## What should a buyer ask for?

Ask the supplier for **every question that used to reach the right page and now goes elsewhere**. Review those cases before approving the update. Keep a second list of the questions the change fixed, so the next repair preserves those gains.

Two edits in this test produced exactly the same score report, down to each language.

| New example | English | Persian | Arabic | Fixed | Lost | Switched between wrong pages |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Taxi pickup](results/pickup.csv) | 31 → 32 | 27 → 28 | 29 → 30 | 5 | 2 | 7 |
| [Damaged order](results/delivery.csv) | 31 → 32 | 27 → 28 | 29 → 30 | 3 | 0 | 0 |

Both improved from **87 to 90 correct out of 144**. The first changed 14 destinations. The second changed three. These examples began with different search indexes. I chose the comparison after seeing the results to show what a score report leaves out.

## How often did that happen here?

I tested **2,608 edits** to a small, fictional catalogue with a single multilingual MiniLM model. Each edit added one phrase per language to the same topic. The evaluation held back three other ways of asking about each of 16 topics.

| Which edits count? | Edits | Edits that lost a correct answer |
| --- | ---: | ---: |
| All edits | 2,608 | 1,617 |
| Combined score rose | 1,618 | 681 |
| Every language score rose | 295 | 19 |

**Those 19 edits repeat just four distinct questions.** Four edits about cash lost the same two card questions in English and Persian. Fifteen about pickup lost the same two destination questions in Persian and Arabic. These are repeated comparisons on constructed examples. They cannot establish a failure rate for real searches.

[All edits](results/edits.csv) · [Selection rules](DESIGN.md) · [Sensitivity to wording](results/counts.csv) · [All questions](data/Questions.tsv)

### Did adding the opposite example help?

I tried all seven remaining additions after each of those 19 edits. This extra test came after seeing the first results.

- **ATM.** Adding the card phrase recovered both lost answers in all four starting sets. It also fixed one more Persian question. All earlier successes survived.
- **Taxi.** Adding the drop-off phrase restored the Arabic destination result. The Persian one was still wrong. Two previously correct pickup questions then failed, one in each language. This happened in all 15 starting sets.

See the [133 follow-up trials](results/repairs.csv). After a fix, rerun the entire question list.

## How do I test a semantic search repair?

An edit can keep every recent success and leave an earlier mistake in place. In this follow-up, 44 of 133 trials kept every correct answer from the last edit. Only 4 also kept every correct answer from the original version. [Compare three search exports offline](REPAIR.md) or inspect the [trial decisions](results/retention.csv).

[Try both repairs without Python](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-repair-v1.0.0/Samadi-Search-Repair.html). Save the HTML file and open it locally. Switch between the taxi and card examples or paste anonymous IDs from three searches.

## Check your own exports

Download and extract the [versioned study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/archive/refs/tags/v1.0.0.zip). From the folder, run this example with Python 3.12 or later. No package installation, model or network is needed.

~~~sh
python3 -B compare.py sample/manifest.csv sample/before.csv sample/after.csv
~~~

Look for `lost_cases`. The sample reports `en-1-1A` and `fa-1-1A`. The [after file](sample/after.csv) deliberately reverses row order. The checker joins by case ID.

1. Make a [manifest](sample/manifest.csv) with one stable case ID, language code and expected page ID per question. Agree on those labels before the test.
2. Keep the questions fixed. Export one result per case from [before](sample/before.csv) and [after](sample/after.csv). Use only anonymous codes. An explicit code such as `REVIEW` can represent no result. It counts as a miss if the expected code differs.
3. Run the command with those three paths. The checker prints a local JSON report with per-language counts and changed destinations. Use `--fail-on-loss` for exit status 1 when a correct answer was lost. Invalid input returns 2. A normal report returns 0 unless the loss flag applies.

Use UTF-8 CSV and the exact headers in the samples. Codes are case-sensitive, start with an ASCII letter or digit and may contain letters, digits, dots, underscores or hyphens, up to 96 characters. Duplicate, missing and extra cases stop the comparison. The checker cannot tell if a supplier changed the underlying question, used an obsolete page ID or supplied a bad reference label. Verify those separately.

## Reproduce and cite

[Method and limitations](METHOD.md) · [Source and model identifiers](data/Inputs.json) · [Python tests](test_search.py) · [Citation](CITATION.cff) · [Business AI buyer’s guide](https://a-samadi.com/studies/business-ai/)

Samadi, Ahmadreza (2026). *Multilingual search evaluation for a help centre*. Version 1.0.0. [Study, data and offline checker](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/v1.0.0).

AI assisted with the examples, labels, translations, analysis, writing and code. No independent review of the languages or labels has been completed.
