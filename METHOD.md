# How to reproduce the search comparison

[Ahmadreza Samadi](https://a-samadi.com/about.html) · [Results and tools](README.md) · [Design note](DESIGN.md)

## Inputs

The [catalogue](data/Topics.tsv) has eight pairs of neighbouring topics. For instance, 1A is a card retained by an ATM and 1B is cash retained by an ATM. Each topic has [four question versions](data/Questions.tsv) in English, Persian and Arabic. Version 0 supplies the example phrases for the main run. Versions 1 to 3 supply 48 test questions per language. A code such as `fa-1-1A` identifies a language, a wording version and an intended topic.

The English and Persian wording of the original card example comes from my video explaining embeddings in [English](https://a-samadi.com/watch/weekly-embeddings-explained.html) and [Persian](https://a-samadi.com/fa/watch/weekly-embeddings-explained.html). I used a new Arabic rendering. All other phrases and titles were constructed for the earlier experiment. The same test cases were used again here. Translations sometimes use informal language.

The intended topic was assigned while writing each question. Assume an ATM context for cash and cards. For meetings, a person's own voice failing to reach others maps to microphone help. Other voices failing to reach that person map to speaker help. These are routing conventions. The catalogue excludes many plausible alternatives. No model sees an answer key or case ID when computing similarities.

## Ranking

1. Use the quantized ARM64 ONNX version of `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` and its tokenizer at the revision in [Inputs.json](data/Inputs.json). Encode each text on its own with special tokens. Mean pool across all token representations in double precision and normalize to unit length. The 240 vectors were identical when encoded in reverse order here. The vectors store 384 little-endian doubles per string, sorted by Unicode string value.
2. In each language compare the question with every title and each indexed example. Compute cosine similarity as the dot product of unit vectors, rounded to eight decimals. A page keeps the higher of its title and example scores. A tie across pages goes to review and earns no credit. No ties across winning pages occurred in the primary edits.
3. For the character baseline, normalize to NFC, case fold, split at non-word characters and underscores, join with one space and pad with two spaces on each side. Compare sets of three-character substrings using intersection size divided by union size, rounded to eight decimals.

## Which changes count?

A starting set contains eight phrases, either one topic per pair (256 sets) or both topics from four pairs (70 sets). The same topic IDs apply in all three languages. All 16 titles remain searchable. Each of the 326 starting sets has eight missing examples. Adding one makes 2,608 directed edits. Different starting sets can reach the same final index. No model is retrained.

The [design](DESIGN.md) was written after the earlier aggregate analysis, before counting these additions. It was recorded locally without external registration. The ATM example maximizes losses among edits that strictly improved each language, then maximizes net gains and uses topic order to break ties. No loss-free edit had the same three gains as this example. The additional taxi and damaged order comparison uses the first of three matches with identical per-language starting and ending counts but different loss outcomes. None shared a starting set. The repair analysis and the count of distinct lost questions were also exploratory.

- [edits.csv](results/edits.csv) lists every primary edit. `loss` counts correct to incorrect, `fix` the reverse and `other` a changed destination among two misses. `parallel` counts question versions that lost the correct page in all three languages. Language columns are counts out of 48.
- [examples.csv](results/examples.csv) identifies the three edits in the reader. Each associated file lists all 144 destinations. A similarity score is a text comparison, not a probability.
- [counts.csv](results/counts.csv) gives overlapping groups for each run. `combined_up` requires a strictly positive combined gain. `each_up` requires strictly positive gains in all three languages. For versions 1 to 3 the indicated version supplies examples and the other three supply test questions.
- [repairs.csv](results/repairs.csv) considers seven possible tenth examples for each of the 19 selected nine-example indexes. `base`, `one` and `two` are the number correct out of 144 after zero, one and two additions. `counterpart` marks the other topic from the same pair. `safe_on_sample` requires every question correct at either earlier stage to be correct at the end. This condition cannot guarantee safe deployment. `given_up` lists questions that lost the correct page on the second edit.

## Sensitivity

| Example version | Model edits improving all three | Of those, with losses | Character edits improving all three | Of those, with losses |
| --- | ---: | ---: | ---: | ---: |
| 0 | 295 | 19 | 205 | 109 |
| 1 | 211 | 128 | 62 | 31 |
| 2 | 0 | 0 | 0 | 0 |
| 3 | 153 | 69 | 4 | 4 |

In version 2 there were no qualifying edits. Its two zero loss counts describe empty groups. The result changes with the phrasing. The edits share labels, topics, questions and starting sets. They measure neither real-world prevalence nor differences in general language ability.

## Reproduce offline

Use Python 3.12 or later, from the extracted project root, with assertions enabled. [Runtime.json](data/Runtime.json) records the exact environment used to encode the vectors. The following commands need only the standard library and the included vectors.

~~~sh
python3 -B study.py
python3 -B crosscheck.py
python3 -B repair.py
python3 -B -m unittest -v
~~~

The main calculation updates the previous winner after each addition. The cross-check ranks all 16 pages from scratch and compares every primary edit. Both use the same vectors and similarities. The tests check the reader data, sample exports, invalid inputs, ties and repair results. To write fresh copies, pass an unused folder name to `study.py` and an unused CSV file path to `repair.py`. The repair command reads the published edits table.

For an optional fresh encoding, provide your own local copies of the two artifacts specified in [Inputs.json](data/Inputs.json) and the packages and architecture in [Runtime.json](data/Runtime.json). The script checks the hashes before use. The project includes no model weights or tokenizer. Numeric agreement may differ on other platforms.

~~~sh
python3 -B data/encode.py ARTIFACT_FOLDER NEW_OUTPUT_FOLDER
~~~

Compare the newly written `vectors.bin` with [the saved vectors](data/vectors.bin) or their SHA-256 digest in the runtime record. No download is made by the script.
