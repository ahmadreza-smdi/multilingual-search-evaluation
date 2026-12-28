# Which AI search results need a review?

**[Ahmadreza Samadi](https://a-samadi.com/about.html) · Business AI evaluation · December 2026**

[Open the offline tool](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/review-judgments-v1.0.0/Samadi-Search-Judgments.html) · [Full offline study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/review-judgments-v1.0.0/Samadi-Search-Judgments-1.0.zip) · [فارسی](fa.md) · [العربية](ar.md) · [Method and commands](Method.md) · [How to cite](Cite.md)

An AI search update can improve the total number of questions answered and still take a useful result away from one customer. If your team has reviewed only part of the results, which articles do you need to check before you know who lost out?

In a fictional support centre, customers see three results. The article about a damaged order fell from third to fourth for a Persian question about a cracked cup. The article that took its place was about cash retained by an ATM. The score of the damaged-order article did not change.

## Can the same score hide a lost answer?

Ahmadreza Samadi tested a release rule on 144 fictional support questions. A question succeeds when the first three search results include at least one useful article. The team wants an improvement **and** wants every previously successful question to stay successful.

| Decisions about the remaining articles | Before | After | Gained | Lost | Passes that rule? |
| --- | ---: | ---: | ---: | ---: | --- |
| Original key · case-00 | 123 | 126 | 4 | 1 | No |
| Accept an alternative for q143 · case-01 | 123 | 127 | 5 | 1 | No |
| Accept an alternative for q095 · case-16 | 123 | 127 | 4 | 0 | Yes |

**The same 127 can mean different things.** In case-01 an extra question finds an answer but q095 still loses one. In case-16 q095 keeps an answer instead. Both alternatives are hypothetical. The original key accepts neither alternative. There is no evidence that a cash article helps with a damaged cup.

### How many answers might the higher total conceal?

Suppose you know only that the number of successful questions increased from 123 to 126. With 18 misses left, as many as 18 old successes could now be misses. It is also possible that all 123 still succeed. For the same set of N questions, if B succeeded before and A succeed after, the possible number of losses runs from **max(0, B − A)** to **min(B, N − A)**. The lower limit counts the unavoidable drop. The upper limit fills as many new misses as possible with old successes.

With the rankings, the intended answers and simulated judgments of every earlier result, the picture changes. Of 18 unjudged pairs, only six can change a question's success. The other 12 already have a useful article alongside them. Across [all 64 ways to mark those six pairs](results/same-total.csv), the total always improves. Exactly 32 combinations lose q095. The other 32 keep it. These counts describe the choices allowed by the model. They give no estimate of the chance that a reviewer will accept an article.

The [six decisions](results/review-first.csv) refer to specific question–article pairs. A 1 in a decision column accepts that pair and a 0 rejects it. Only the column for q095 and fa-1B decides whether **any** previous success was lost. Checking that pair settles this particular release rule. To report all gains and exact totals, check the other five too.

### Repeat the check

This extra comparison was designed after the display study and the six review decisions were known. From the extracted folder, use Python 3.10 or later.

~~~sh
python3 -B same_total.py --totals 144 123 126
python3 -B same_total.py
python3 -B -m unittest discover
~~~

The first command works with your own three integer counts on the same questions. The second verifies [the worked example](same_total.py) for edit 281 at three results. The [tests](test_same_total.py) also compare two extreme assignments of the other unknowns and enumerate every small set of paired outcomes up to six questions.

## Try the decision

Save the [HTML file](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/review-judgments-v1.0.0/Samadi-Search-Judgments.html) and open it in a browser. It includes its fonts, calculations and worked example. The page makes no network requests.

1. Start with **Old results and key**, showing three results. The original answer key is known, and every article on the old screen has a simulated judgment. The new screen has a useful article for at least three more questions overall. One previous success is still at risk.
2. Inspect **q095**. The only question left for this case is whether the newly visible article fa-1B helps the customer. Choose **Use study label**. The original key rejects it and the possible loss becomes a confirmed loss under that rule.
3. Select **Undo**, then **Yes** to see what would happen if an alternative were useful. This is a hypothetical judgment. It does not change the study key.
4. Choose **Start over** and **Replay study decisions**. The old list helped on 123 questions and the new list on 126. Four gained a useful article and one lost it.
5. Compare the English, Persian and Arabic versions below the question. Use the source IDs when reporting which question changed.

| Wording in the same example | Question ID | Intended article rank before | After | At three results, using the answer key |
| --- | --- | ---: | ---: | --- |
| English | q107 | 2 | 2 | Visible both times |
| Persian | q095 | 3 | 4 | Lost |
| Arabic | q106 | 14 | 14 | Outside both lists |

The three questions use parallel wording. Their ranks and judgments are separate. This example cannot establish a difference in quality between languages.

## Check the possible loss first

If the release condition is “no question that used to work may stop working,” one of the six decisions matters immediately. Only q095 can lose an answer. The other five can add a success or leave a miss unchanged. A positive total cannot settle this release condition.

The [six open decisions](results/review-first.csv) list the possible loss first. For another dataset, run the [review queue](review_queue.py) against your own rows. A confirmed loss is already enough to fail that condition, even if other judgments remain open. A zero maximum loss covers only the supplied questions, rule and screen size.

## What is already known changes the workload

These are the same 144 fictional questions, the same two rankings and the same limit of three. Each unknown is a distinct question–article pair visible in at least one list. The last column uses the original one-answer rule for each additional decision.

| Evidence at the start | Unjudged pairs | Questions with uncertain change | Possible net change | Simulated checks to settle each direction |
| --- | ---: | ---: | ---: | ---: |
| No judgments | 454 | 22 | −22 to +22 | 54 |
| Intended answers accepted | 327 | 10 | −6 to +9 | 25 |
| Intended answers plus old screen judgments | 18 | 6 | +3 to +9 | 6 |
| All study judgments | 0 | 0 | +3 | 0 |

The first row is an additional sensitivity check. The other three starting points were specified in the [design note](Design.md). With the intended answers alone, the same review order could require 15 to 35 decisions depending on what a reviewer accepts. The 25 decisions are one replay. They leave 302 visible pairs unjudged because the direction of each change is already known. They do not establish both absolute totals. There is no measured labour saving.

[Decision trail for the old screen](results/decisions-prior.csv) · [Answer key only](results/decisions-target.csv) · [Counts for four examples and 16 limits](results/results.csv) · [Alternative decisions](results/sensitivity.csv)

## Check your own lists

Open **Use my CSV**. Paste the [small example](examples/compare.csv) with its header or open a local CSV. Start with two displayed results. Use anonymized IDs and consult your actual source material before choosing Yes or No. Several articles may be useful for the same question. A question can be settled even if the usefulness of some shared results remains unknown.

**Save rows** keeps judgments and ranks for another session. **Save report** lists the possible outcomes and the next article to review. To resume, open the saved rows at the same limit. Keep your input and exported files private. Use the [Python checker](result_review.py) to calculate the same bounds without the interface.

## Evidence and limits

This is a follow-up to [the display limit study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/display-depth-v1.0.0/depth). It reuses edit 281 from a single text model. The new calculation hides labels and reveals them according to a stated rule. No new model or human judgment was collected. It measures whether any useful item is inside a displayed list. It cannot establish that the user read the result, solved their problem or preferred the order.

AI assisted with the analysis, software, writing and translation. The work and translations have no independent human review.
