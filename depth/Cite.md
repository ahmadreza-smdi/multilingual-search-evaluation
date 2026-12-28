# Cite the result you checked

Samadi, Ahmadreza (2026). Search results at the display limit. Version 1.0.0. GitHub, 25 December 2026.

<https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/tag/display-depth-v1.0.0>

[Plain text](citation.txt) · [CSL-JSON](citation.csl.json) · [RIS](citation.ris) · [BibTeX](citation.bib) · [Citation File Format](CITATION.cff)

After importing, check that the reference includes **display-depth-v1.0.0**. If a reference style drops the URL, keep the release link with your citation. The citation files on the main branch include the direct link. The original release files are unchanged.

## Check the cracked cup example

Edit 281, indexed wording 0, query q095 (fa-1-6B), display limit 3. The question was “سفارشم اومد ولی فنجون ترک خورده بود” (“My order arrived, but the cup was cracked”). The help centre shows three results.

| Article | [Before the edit](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/d682a6435a25aad7bedbc7301837528bdc62aa4f/depth/results/screen/before.run#L1505-L1520) | [After the edit](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/blob/d682a6435a25aad7bedbc7301837528bdc62aa4f/depth/results/screen/after.run#L1505-L1520) | What a customer sees |
| --- | ---: | ---: | --- |
| Damaged item (fa-6B) | 3 | 4 | Drops out |
| Cash retained by an ATM (fa-1B) | 16 | 3 | Appears |

The damaged-item score stayed at **0.28781980**. The ATM article rose above it. The links in the table identify lines 1505–1520 of the two ranking files at the released commit. Offline, find **q095** in [before.run](results/screen/before.run) and [after.run](results/screen/after.run). The [case table](results/screen/cases.csv) gives the intended article for all 144 questions.

**A finding to cite**

> In Ahmadreza Samadi’s fictional help centre, the intended article appeared in the first three results for 123 of 144 questions. After a search edit, that count rose to 126. Four questions gained their intended article and one lost it.

All 77 previously correct first results stayed correct and five more became correct. A report about first place alone would have missed the loss at three.

## Check the wider comparison

Find **all_up_none_lost** at depth **3** in the [summary table](results/depths.csv). Of 276 edits that improved first place in each language and kept every previous first-place success, 232 lost at least one intended article at three. Only **six questions** and **two added examples** account for those losses. [Inspect the individual losses](results/lost-at-three.csv).

One model, 144 fictional questions and one intended article per question. These counts do not estimate a customer failure rate. The wider comparison and the cracked cup example use the same fictional catalogue. AI assisted with the work. It has no independent review.

## Which study belongs in the reference?

Use this supplement for display limits and deeper ranks. The [original study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/v1.0.0) covers first-place results. No DOI has been assigned to this supplement.

[Ahmadreza Samadi](https://a-samadi.com/about.html) · [English](README.md) · [فارسی](fa.md) · [العربية](ar.md)
