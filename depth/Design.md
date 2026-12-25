# How many results does the customer see?

Ahmadreza Samadi · Business AI evaluation · Follow-up design · 25 December 2026

A team approves a change because the first answer improved. Its help centre displays three articles. Did the intended article disappear from any of those lists?

This is a retrospective extension of the [published help centre comparison](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/v1.0.0). Its top-one outcomes and three named examples are already known. The choices below precede calculating the deeper ranks for this extension. This is a local design note without external registration.

## Primary check

1. Use the 2,608 primary one-example edits from the original study. Keep wording version zero as the index example. Evaluate versions one to three in each language, 144 questions in all. Use the same saved model vectors, maximum of title and available example scores and eight-decimal rounding. Keep only the 16 articles in the query language. Keep the original single intended answer unchanged.
2. Select every edit that increases the number of correct first results in **each** language and retains **all** previously correct first results. Check the counts against the published rows before interpreting the extension.
3. For a three-result display, count edits where any intended answer moved out of view. Also count edits where the total number of answers in view fell, stayed the same or rose. Report gains and losses together. Repeat at every cutoff from one to 16, with results for all edits and for all edits improving first place in every language as comparisons.
4. Count distinct edited articles, affected questions and distinct pairs of edited article and affected question as well as edit counts. Many edits share the same content. Do not treat the fraction as a failure probability. For an exact tie straddling any reported boundary, stop before using the count and report the ambiguity.
5. Export the three original examples. For the worked follow-up use the first qualifying edit with a loss at three in the original CSV order. If there is none, use the first qualifying edit. Within it, choose the first loss in the published query order, or the first query if none. Include all questions so the reader can inspect any case.

## Verification and scope

Compare full ranked run files with a separate implementation. Confirm that only the edited article can move up, so a different article can drop by at most one place. One extra slot is a diagnostic for this single change, not a recommendation to expand all result lists.

These are fictional help questions, provisional relevance labels and a single model. The cutoffs model different interfaces. There are no customer logs, clicks, user studies, independent judgments or evidence of adoption. Treat the study as a way to examine a release decision.
