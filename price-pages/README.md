# How much did ranking add after matching both prices?

[Ahmadreza Samadi](https://a-samadi.com/about.html) · 21 December 2026 · [فارسی](fa.md) · [العربية](ar.md)

**Search found the right page 13 times out of 13. How many times could it actually have picked a wrong page?**

Three. A filter kept only pages showing both dollar amounts in the question. In six cases it left a single page. In four more it left two pages that both supported the claim. Only the remaining three cases could tell us whether the ranking helped.

[Try six statements offline](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/price-pages-v1.0.0/Samadi-Price-Pages.html) · [Download the data and code](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/download/price-pages-v1.0.0/Samadi-Price-Pages.zip) · [Inspect all 13 choices](selection.json)

## Same amounts, different evidence

Two pages show both **2 dollars** and **4 dollars**. Which one would you cite for the cost of 20 extra model calls?

| Source | 2 dollars | 4 dollars |
| --- | --- | --- |
| [Model calls, page 5](https://a-samadi.com/assets/writing/small-ai-models-task-routing-explained/small-ai-models-task-routing-explained-carousel.pdf#page=5) | First 100 calls in total | Next 20 calls in total |
| [Café, page 8](https://a-samadi.com/assets/writing/how-many-coffees-to-break-even/how-many-coffees-to-break-even-carousel.pdf#page=8) | Amount per cup toward fixed costs | Selling price per cup |

Now ask whether the extra calls cost **2 dollars** and the first 100 cost **4 dollars**. Neither page supports that sentence. Search still puts the model page first in all three languages. The page helps you correct the mistake.

Open the downloaded HTML file in a browser. Choose a page or **Neither page**. The exercise scores finding evidence and rejecting a swap separately. The six statements cover only the three cases where the filter kept a misleading alternative. The cards summarize fictional examples from the English PDFs. Your answers stay in the open tab.

## What a perfect result hides

| How the first page was chosen | Originals with support on the first page, out of 13 |
| --- | ---: |
| Rank all 281 pages by similarity | 10 in each language |
| Match both amounts, then take the earliest page ID | 11 |
| Match both amounts, then take the last page ID | 12 |
| Match both amounts, then pick at random for each question | 11.5 expected |
| Match both amounts, then rank by similarity | 13 in each language |

The random choice gets ten cases for free and has a one-in-two chance on each of the other three. This gives an average of **11.5**. The ranking found the right page on all three difficult choices. That is a small comparison, especially since two questions share the same two pages.

The model also gave the swapped sentence a higher top similarity score in [3 English, 8 Persian and 6 Arabic comparisons](results.json) after filtering. Each count is out of 13. A search score measures closeness. It cannot tell a buyer which amount belongs on an invoice.

## Try it in a supplier demo

Give the supplier two pages with the same amounts and different labels. Ask which page supports a statement, then swap only the amounts. Request the candidate list **before ranking**. Record three things separately.

1. Could a wrong page survive the filter?
2. Did the top page support the original statement?
3. If the product answers questions, did it reject or correct the swap?

This study measured page retrieval. The third question needs a separate answer test.

## Reproduce and cite

Extract the ZIP, open its folder and use Python 3.10 or later with the standard library.

```sh
python3 -B recount.py
python3 -B selection.py
python3 -B -m unittest -v
```

[Methods and limitations](METHODS.md) · [All comparisons](price-claims.csv) · [Illustrated sources](pages.csv) · [Citation file](CITATION.cff)

These are 13 selected examples from five guides. Seven use the same café. One model searched 281 English page transcripts. The language editions reuse the same claims. This is a retrospective, AI-assisted study with no independent human review of translations or labels. It does not measure customer outcomes or generated answers.

Samadi, Ahmadreza (2026). *How much did ranking add after matching both prices?* [Version 1.0.0](https://github.com/ahmadreza-smdi/multilingual-search-evaluation/releases/tag/price-pages-v1.0.0). [RIS](citation.ris) · [BibTeX](citation.bib)
