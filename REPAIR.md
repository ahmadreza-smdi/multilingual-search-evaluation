# Can a search repair pass while the original error stays open?

[Ahmadreza Samadi](https://a-samadi.com/about.html) · Business AI evaluation · [فارسی](fa.md#repair) · [العربية](ar.md#repair)

**Yes.** If the last version already lost the answer, comparing only with that version can miss the problem. Keep the IDs of questions answered correctly in either earlier version. Check them again after the repair.

A customer says [“The machine swallowed my card”](results/atm.csv#L2). The original search showed the card page. One edit sent the customer to the cash page. A second edit about taxi drop-offs kept every correct result from the cash edit. The card question in English and Persian still went to the wrong page.

## Which version should the buyer accept?

The original answered 79 of 144 fictional questions correctly. The cash edit fixed six and lost two. It answered 83 correctly. Across the two versions, **85 distinct questions** had worked at least once. Compare the next version against all 85 by ID.

| Alternative addition after the cash edit | Correct out of 144 | Kept all 83 | Kept all 85 | Card questions still wrong from the original loss |
|---|---:|---|---|---:|
| [Taxi drop-off](sample/dropoff.csv) | 83 | Yes | No | 2 |
| [ATM card](sample/card.csv) | 86 | Yes | Yes | 0 |

Only the card addition meets this retention rule. It also gets one more Persian question right. The remaining 58 questions are still wrong. Passing this check establishes retention on these cases. A buyer still needs a quality target for the entire test.

## Try both repairs in a browser

[Save the HTML checker](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/search-repair-v1.0.0/Samadi-Search-Repair.html) and open it locally. Switch between **Taxi destination** and **Bank card**. The first leaves two failures open. The second restores both. Select **My data** to paste your answer key and three runs or open the four sample lists to edit them. You can switch languages without changing the inputs.

Use plain, unquoted CSV with the exact headers and 1 to 10,000 rows per list. Use anonymous codes. All calculations run locally. The exported CSV includes your IDs and results. Import ID columns as text to preserve long codes and leading zeros. The tool checks the codes supplied. A person still needs to verify the questions and expected pages.

To verify the saved file, run `python3 -B reader/build.py` in the project folder. Use `node reader/test.cjs` to check the comparison logic with Node.js. The Python commands below work independently of the HTML reader.

## Run it locally

[Download the current project](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/archive/refs/heads/main.zip) and extract it. Run the following separately from the top folder with Python 3.12 or later. These commands use the standard library and local files.

~~~sh
python3 -B compare_repair.py sample/manifest.csv sample/before.csv sample/after.csv sample/dropoff.csv
~~~

Expect exit code 1. In `original_losses_still_open`, look for `en-1-1A` and `fa-1-1A`. These IDs are missing from the correct answers in both later versions.

~~~sh
python3 -B compare_repair.py sample/manifest.csv sample/before.csv sample/after.csv sample/card.csv
~~~

Expect exit code 0. Both IDs appear in `original_losses_recovered`. One extra ID, `fa-3-1A`, appears in `first_correct_on_candidate`.

## Check your supplier's repair

1. Freeze one [case list](sample/manifest.csv) with case ID, language and expected page. Save the original, edit and proposed repair as three separate [top-result exports](sample/before.csv). Put their paths in that order. Keep the question and expected answer fixed across runs.
2. Use anonymous codes and the exact headers. Each case must appear once in every file. An explicit no-result code can represent a miss. Choose one that is never an expected page. The [format rules](README.md#check-your-own-exports) also apply here. Exit code 2 means the input could not be compared.
3. Review `original_losses_still_open`, `new_gains_lost` and `lost_after_two_successes`. They distinguish a still-broken answer, an improvement that disappeared and a new failure on a previously stable question. Any of the three produces exit code 1.
4. Save the report locally. It contains case IDs. An exit code of 0 can occur even if all three runs are wrong on every question. Check the number correct and the number missed throughout. If several pages are acceptable or results below first place matter, use a [ranked comparison](judgments/README.md).

## How often did the choice of baseline matter here?

The [original follow-up](results/repairs.csv) tried seven additions after each of 19 edits that improved every language score while losing correct answers. I compared the two retention rules on the same 133 trials.

| Result of checking correct answers by ID | Trials |
|---|---:|
| Kept every success from both earlier versions | 4 |
| Kept every success from the last version alone | 40 |
| Lost at least one success from the last version | 89 |

Only four of the 44 trials that kept every success from the previous edit also kept every success from the original. The other 40 each left two earlier losses unresolved. These are repeated cases. The original losses across the 19 edits involve only four distinct questions. This is a follow-up analysis of one model and fictional questions. It cannot estimate a real supplier's failure rate.

[Trial decisions](results/retention.csv) match the [earlier rows](results/repairs.csv) by file line, counting the header as line 1. Lines [65](results/repairs.csv#L65) and [69](results/repairs.csv#L69) give the card and drop-off alternatives above. To rebuild both exports and check the counts against the saved vectors, run the following.

~~~sh
python3 -B replay_repairs.py
python3 -B -m unittest test_compare_repair
~~~

[Comparison code](compare_repair.py) · [Replay](replay_repairs.py) · [Tests](test_compare_repair.py) · [Original method](METHOD.md) · [What if the export ends in a tie?](https://a-samadi.com/studies/ai-multilingual-search-evaluation/#export)

Samadi, Ahmadreza (2026). *Can a search repair pass while the original error stays open?* [Study and examples](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/main/REPAIR.md). AI assisted with code, analysis, writing and translation. No independent review.
