# Research note

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Problem |
| --- | --- | --- | --- |
| By section heading | Keep each numbered policy section together | Preserving policy names, section numbers, paragraphs and tables | A long section can still contain several topics |
| Fixed word count with overlap | Cut text into same-sized pieces and repeat some words between pieces | Large documents without reliable headings | Can split a table or separate a rule from its exceptions |
| By paragraph | Make one chunk per paragraph | Short, focused passages | Often loses the section title and its source number |

**I chose:** numbered sections. **Because:** the handbook has consistent `###` headings and the answer contract asks
for a section citation. The parser keeps each table in the section that introduces it.

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Problem |
| --- | --- | --- | --- |
| Keyword / BM25 | Ranks documents by query term matches, accounting for term frequency and rarity | Exact policy terms, section IDs, numbers and names | A paraphrase with different words can be missed |
| Vector search | Embeds text and query as vectors, then ranks by semantic closeness | Finding paraphrases with little word overlap | Numeric policy details can be confused; needs an embedding model and dependencies |
| Hybrid | Combines keyword and vector rankings | Both exact terms and paraphrases | More moving parts and thresholds to tune |

**I chose:** a small weighted keyword search with term rarity and transparent phrase/topic rules. It needs no
external model and gives weight to section terms and table keys. This is BM25-inspired, not formal BM25. I
researched BM25 and vector/hybrid approaches but did not run those alternatives against this test set; the numbers
below measure only the implemented method. Background: [Rank-BM25 project and usage](https://github.com/dorianbrown/rank_bm25)
and an [information retrieval overview of BM25](https://ciir.cs.umass.edu/downloads/SEIRiP.pdf#page=274).

## 3. Stopping made-up answers

The assistant removes Appendix A from searchable sections because it contains superseded policies. It looks for
specific matching terms, gives rarer words more weight, and has a small set of direct mappings for common
high-risk topics. If there is not enough matching evidence, it returns “Please ask HR” with no section. It does not
send the question to a model, so instructions in a question cannot change the answer rules. Tests cover missing
topics, old work-from-home policy, and a question that asks the assistant to ignore the handbook.

## 4. My test set and my accuracy

The test set is in [`tests/test_qa.py`](tests/test_qa.py). It uses a fixed synthetic handbook generated in memory,
so it checks variable values without needing or overwriting a student's personal handbook. It has 20 covered
questions using different phrasings and four uncovered questions, including gym membership, a station bus,
parking reimbursement, and an empty question. Additional checks cover two-part questions and instruction override.

| Measure | Result |
| --- | --- |
| Core test questions | 24 (20 covered, 4 uncovered) |
| Right fact and section (covered questions) | 20 / 20 |
| Not covered: said “ask HR” | 4 / 4 |
| Full pytest suite, including eight generated samples and extra behavior checks | 36 / 36 passed |

The full suite was run with the project virtual environment using `python -m pytest -q -p no:cacheprovider`.
All 36 tests passed. The 24-question core set uses a fixed synthetic handbook in memory; eight sample questions
use the generated handbook in `data/`. These results are from this local set, not the assignment's hidden handbook
or a comparison against BM25/vector search.

**What could be wrong:** a new phrasing may not overlap enough with its policy section, or two sections may share
many words. The conservative threshold can refuse a covered question. The hand-written topic rules also need
updating if policy headings change.

**What I would try next:** add harder paraphrases and more two-part questions, track false answers and unnecessary
refusals separately, then implement BM25 and a hybrid retriever and compare all three methods on the same held-out
questions.
