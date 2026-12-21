# Price evidence in multilingual search

[Ahmadreza Samadi](https://a-samadi.com/about.html) · [Version 1.0.0](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/tag/price-pages-v1.0.0) · 21 December 2026

This is a separate dataset from the help centre exercise in the parent directory. All amounts are illustrative. The two examples using 2 and 4 dollars require different pages, although the filter returns the same list. Compare [page 5 of the model guide](https://a-samadi.com/assets/writing/small-ai-models-task-routing-explained/small-ai-models-task-routing-explained-carousel.pdf#page=5) with [page 8 of the café guide](https://a-samadi.com/assets/writing/how-many-coffees-to-break-even/how-many-coffees-to-break-even-carousel.pdf#page=8). For another failure mode see pair 2. Page 5 describes **20 calls**. The comparison with **20 dollars** is on [page 6](https://a-samadi.com/assets/writing/small-ai-models-task-routing-explained/small-ai-models-task-routing-explained-carousel.pdf#page=6).

## Recount the results

Use Python 3.10 or later with assertions enabled in the extracted folder. The scripts use the standard library and read local files.

```sh
python3 -B recount.py
python3 -B selection.py
python3 -B -m unittest -v
```

The first script verifies 78 rows in [price-claims.csv](price-claims.csv) and six summaries in [results.json](results.json) using 21,918 saved similarity scores. The second prints [selection.json](selection.json), including each list of page IDs, the supported subset and the first page found for each sentence. The ZIP includes the scores and page index. It omits full transcripts, model weights and embedding vectors. It reproduces the ranking and arithmetic from saved scores. Re-encoding the texts requires additional inputs.

## How many choices did ranking have to make?

The second analysis is retrospective. The results were already known before counting the alternatives. In [pairs.json](pairs.json), take the two amounts and keep pages in [pages.csv](pages.csv) with both values. Six lists have one page. Four have two supporting pages. Only pairs 1, 10 and 13 have a supporting page and an unrelated page. The exercise uses exactly these three originals and their three reversals. The two cards in each question summarize the source pages. The reader can reject both pages.

For an original statement with **s** supporting pages among **m** candidates, an independent uniform pick has probability **s/m** of success. Add those fractions to get 10 + 3 × ½ = **11.5**. Every way of choosing one page per question has the same probability under this rule. There are 128 ways because seven questions have two candidates. Counting them gives the following distribution.

| Correct originals | 10 | 11 | 12 | 13 |
| --- | ---: | ---: | ---: | ---: |
| Ways | 16 | 48 | 48 | 16 |

For each row, each existing count can stay put in **m − s** ways or increase by one in **s** ways. The script starts at zero hits with one way. The fraction 16/128 applies only if each question gets its own independent draw. A rule that always chooses the same page for a given unordered pair of amounts cannot get both pair 1 and pair 10 right. The calculation illustrates a selection rule. It is not a significance test.

## Do higher scores separate correct statements from reversals?

After filtering, every reversed sentence retrieved a page supporting the original. The same page came first for both sentences in 13 English, 12 Persian and 13 Arabic pairs. In Persian pair 4 the two pages both support the original. Over all 13 pairs, the reversed score exceeded the original score 3, 8 and 6 times respectively. On the three pairs where the filter kept a wrong page too, the counts were 0, 3 and 2. The same cases recur in all languages, so these counts cannot establish a language ranking.

## Read one row

The pair number points to a one-based position in pairs.json. The two IDs identify the original and reversed claims in scores.json. Each list follows pages.csv from P001 through P281. Page IDs identify English transcripts. The number column is the page in the linked illustration. Some PDF viewers ignore the page fragment. The cents column lists distinct printed dollar magnitudes, disregarding signs, separated by spaces. For example, 600 is six dollars.

A supporting page has to show both dollar amounts and their stated roles. The support_pages field lists the pages credited in the key. Search ranks pages by descending score and breaks ties by earlier ID. The all rows use every page. The both rows consider only pages containing both magnitudes. The support_rank is the earliest supporting page for the original. No page supports the reversal according to the answer key. first_reversed names the closest match regardless of correctness.

Each score is a dot product of normalized embeddings. The model was sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42, with model_qint8_arm64.onnx. I collapsed whitespace and encoded one text at a time, averaged last-layer vectors including boundary tokens and normalized to unit length. The longest input had 121 tokens. No input was truncated. All source transcripts are English. The same 13 pairs appear in English, Persian and Arabic.

A pair passes a minimum-score rule if the original's first page supports the claim, the score reaches the minimum and the reversal's first score falls below it. The best shared cutoff count tries all 26 scores and the option of accepting nothing for each language and search separately. Separate cutoffs allow a different value per pair. Both are optimistic calculations after observing outcomes.

## Scope

The 13 examples came from five of the 38 guides and were selected after inspection. Seven concern the same café. Only the 19 transcripts with dollar signs were checked against the illustrations for monetary values. A sign missed during transcription could change the candidates. Ten of the 13 pairs have only supporting candidates after the amount filter. The language versions reuse cases. The tests measure search similarity on these examples. No generated answers, production systems, suppliers or commercial results were evaluated. AI assisted with design, translation, writing and code. The translations and key have no independent human review.
