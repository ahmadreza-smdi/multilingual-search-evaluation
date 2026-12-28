# Why did an ATM example hide help for a cracked cup?

[Ahmadreza Samadi](https://a-samadi.com/about.html) · Business AI evaluation · [فارسی](fa.md) · [العربية](ar.md)

**A customer could find the right article in three results yesterday. Today they need four. Would your search report catch that?**

In a fictional help centre, a customer wrote in Persian, “سفارشم اومد ولی فنجون ترک خورده بود” — “My order came but the cup was cracked.” The article for damaged items ranked third.

An editor added a cash withdrawal example to the ATM article in each of three languages. The first result improved for five questions. Every previous first-place success held. A screen showing three results looked better overall too. But the ATM article moved above the damaged-item article for the cracked cup, leaving it fourth.

## Try the screen your customer sees

Open [Samadi-Search-Depth.html](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/display-depth-v1.0.0/Samadi-Search-Depth.html) locally in a browser. On GitHub, download the HTML file first. The reader works offline, including all 144 questions and the three language views.

1. Leave the display at **3**. Notice the damaged-item article keeps its similarity score. Another article overtakes it. Select any question under **Lost** or **Gained** to see the corresponding lists.
2. Choose **1**. Every previously correct first result remains correct. The cracked cup stays outside the display both times.
3. Choose **4**. Both lists now include the damaged-item article. Three other queries lose their intended article at this new limit.

| Results shown in each list | Correct article visible before | Visible after | Gained | Lost |
| --- | ---: | ---: | ---: | ---: |
| 1 | 77 | 82 | 5 | 0 |
| 2 | 113 | 115 | 4 | 2 |
| 3 | 123 | 126 | 4 | 1 |
| 4 | 131 | 132 | 4 | 3 |
| 5 | 132 | 136 | 4 | 0 |

Each row compares the same 144 questions at one fixed display limit. The intended answer is the article selected when the question was written. A visible article is an opportunity to choose it. This test cannot tell whether a person would use the article or solve the problem.

## What a buyer can ask for

**“For the number of results our customers actually see, which questions lost their answer?”**

- Fix the intended article for each test question before comparing versions. Include uncommon requests and topics that sound alike.
- Get both ordered lists for the same question IDs. Review cases that disappeared even if the overall count rose.
- Check each interface separately. An assistant that chooses one article and a phone screen that shows three can give different verdicts on the same search update.
- Keep a record of the reason for each accepted loss. If several articles are equally useful, use a review method that permits multiple answers. This checker assumes one.

## How far does the example travel?

Of 2,608 edits to the same small catalogue, **276** improved the first-place count separately in English, Persian and Arabic and kept all previous first-place successes. At three results, **232** of those edits pushed at least one intended article outside the list. In **200** of the 232, the overall count stayed level or increased.

Those 232 edits are highly repetitive. Only **six distinct questions** lost their article, involving just **two added examples**. Changing the wording changed the result. This shows how a release rule can fail. It cannot estimate a production failure rate.

The worked example is edit 281, selected by file order using the [follow-up design](Design.md). It uses one multilingual MiniLM model and fictional questions. The first-place outcomes were known before this follow-up. AI assisted with the analysis, examples, translations and code. The work has no independent human review.

## Check the evidence

[Reproduce the study or compare your own rankings](Method.md) · [144 case records](results/screen/cases.csv) · [All display limits](results/depths.csv) · [Individual losses](results/lost-at-three.csv) · [How to cite](Cite.md)

The [original study](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/tree/v1.0.0) tested first-place results. This extension keeps its catalogue, inputs and ranking method. It asks which intended answers cross a display boundary.

## Cite this comparison

**Ahmadreza Samadi (2026).** [Search results at the display limit, version 1.0.0](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/tag/display-depth-v1.0.0). For the cracked cup example, cite edit 281, query q095, indexed wording 0 and a display limit of three.

[Check the two rankings](Cite.md) · [Plain text](citation.txt) · [CSL-JSON](citation.csl.json) · [RIS](citation.ris) · [BibTeX](citation.bib)
