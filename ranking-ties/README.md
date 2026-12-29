# Can rounded search scores change which answer appears?

[Ahmadreza Samadi](https://a-samadi.com/about.html) · Business AI evaluation · [فارسی](fa.md) · [العربية](ar.md)

**Yes, if someone sorts the results again.** In a fictional help centre with three slots, a two-decimal export changed 75 review decisions across 2,608 edits when the lower article ID won a tie. Just 2 questions accounted for every change in the list of lost answers under that rule.

[Try the offline reader](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/ranking-ties-v1.0.0/Samadi-Ranking-Ties.html) · [Download the Python checker and data](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/ranking-ties-v1.0.0/Samadi-Ranking-Ties-1.0.zip) · [Inspect all 2,608 edits](losses.csv) · [Cite this study](Cite.md)

## A card left inside a cash machine

The customer wrote “کارتم توی عابربانک موند و بیرون نیومد” in Persian. The ATM kept the card. The article about a retained card was third, the last answer on screen. Edit 1600 added an example about switching off subtitles. That unrelated article edged past the card article.

| After edit 1600 · question q108 | Score | Rank | Export | Rank if the lower ID wins |
|---|---:|---:|---:|---:|
| 8B · Turn off subtitles | 0.25135178 | 3 | 0.25 | 4 |
| 1A · Card retained | 0.24857068 | 4 | 0.25 | 3 |

The team reviewing the rounded file would still see the card article. Someone using the original ranking would miss it on the three-result screen. **Rounding the labels on the screen alone leaves the order intact.**

Now try edit 1605. The same question began with a different index. The article moved from fourth to fifth, both outside the first three. Rebuilding the starting list put it third and created an apparent loss. These are separate comparisons.

## Would the release decision change?

Flag an edit if even one question loses its intended article from the first three results. The eight-decimal order flagged 1,440 edits. For the two-decimal export, keep the same rule for resolving ties before and after each edit.

| ID first | Flags | Removed | Added | Different decisions | Edits with different loss lists |
|---|---:|---:|---:|---:|---:|
| Lower | 1,429 | 43 | 32 | 75 | 180 |
| Higher | 1,446 | 32 | 38 | 70 | 129 |

For the lower ID rule the total falls by only 11. Comparing the edits one by one reveals 43 flags removed and 32 added. Another 105 edits still had a flag but a different list of affected questions. At three decimal places both rules reproduced the loss lists for three slots. With five slots and lower IDs first, 9 decisions still changed. There is no general precision guarantee here.

## Check your own search results

Ask for the full order delivered to the screen, scores before rounding and the rule used to break ties. Compare the affected question IDs before signing off. If the tie reaches the last row in the export, ask for more results.

In a fresh copy of the ZIP, run these commands from the ranking-ties folder with Python 3.10 or later. No packages or network access are needed.

~~~sh
python3 -B study.py --edit 1600 --out trial
python3 -B audit.py --qrels trial/answers.qrels --before trial/before.run --after trial/after.run --k 3 --places 2
~~~

In the JSON, served.lost and desc.lost contain q108. asc.lost is empty. Replace the three paths with your own TREC-style run files and qrels. Keep at least one result beyond the display limit. The checker counts a hit when any known positive appears in the first k results. [Input format, warnings and exit codes](Method.md) · [All 36 comparisons](summary.csv)

This exploratory follow-up reuses 144 fictional questions in English, Persian and Arabic with one model and one provisional target per question. Many edits share an index. These are repeated simulations without customer outcomes or independent review. Prepared with AI assistance.

[Read the original display study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/display-depth-v1.0.0/depth/README.md) · [Which question should a person check first?](https://a-samadi.com/studies/ai-multilingual-search-evaluation/#review-order) · [Versioned release](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/tag/ranking-ties-v1.0.0)
