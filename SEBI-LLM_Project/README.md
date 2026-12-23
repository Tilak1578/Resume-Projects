# SEBI Mutual Fund Regulatory Intelligence Copilot

A retrieval-augmented question-answering system over SEBI's mutual fund
regulations. It answers regulatory questions with page-level citations, and
refuses to answer when the evidence isn't there. Built as a 30-day, CPU-only
learning project.

A second, smaller component — a LoRA fine-tuned "query planner" — converts
questions into structured retrieval instructions, as a separate fine-tuning
exercise.

## Technologies used

| Area | Tools |
|---|---|
| Document extraction | PyMuPDF |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector database | Qdrant |
| Keyword search | BM25 (`rank_bm25`) |
| Reranking | Cross-Encoder (`ms-marco-MiniLM-L-6-v2`) |
| Generation LLM | Qwen3 1.7B via Ollama |
| Orchestration | LangChain |
| Fine-tuning | Hugging Face Transformers, PEFT (LoRA), TRL |
| API | FastAPI |
| Interface | Streamlit |

## Knowledge base

42 official SEBI mutual fund regulatory documents across 8 categories
(Master Circulars, Scheme Categorization, NAV & Valuation, Investor
Protection, Disclosure, Risk Management, Advertisement, ESG). Each document
is tracked in a registry (`document_registry.csv`) recording whether it is
`current`, `superseded`, or `historical`, so the system can prefer current
rules and cite the right source. Of the 42: 12 current, 11 superseded, 19
historical.

## Pipeline

1. **Extract & clean** — PyMuPDF extracts text page-by-page (2,787 pages);
   footers, broken lines, and formatting noise are cleaned up.
2. **Chunk** — documents are split using section/clause-aware chunking
   (12,701 chunks total), each tagged with document ID, section, page range,
   and category.
3. **Embed & index** — chunks are embedded and stored in Qdrant, with
   metadata filtering by category and document status.
4. **Retrieve** — dense (embedding) and BM25 (keyword) search run in
   parallel and are combined with Reciprocal Rank Fusion, then reranked with
   a cross-encoder down to the final top 5. On a 70-question benchmark,
   hybrid retrieval with reranking was the best-performing configuration:
   75.7% Hit Rate@5, 80.0% Hit Rate@10, 0.5485 MRR.
5. **Generate** — retrieved passages are given to Qwen3 1.7B with a prompt
   that restricts it to the supplied context and requires a citation tag on
   every factual sentence.
6. **Guard against hallucination** — every answer passes three checks before
   being returned: (a) a retrieval-score gate that abstains before even
   calling the LLM if nothing relevant was found, (b) the model's own
   "insufficient evidence" self-check, and (c) citation verification, which
   confirms every cited sentence points to a real retrieved passage and has
   enough word overlap with it (tuned to a 0.3 support threshold).
7. **Serve** — a FastAPI backend (`/ask`, `/retrieve`, `/health`) wraps the
   pipeline; a Streamlit app displays the answer, a confidence indicator
   built from real retrieval signals (not an invented percentage), and an
   expandable view of every cited source passage.

## Fine-tuning experiment: the query planner

`HuggingFaceTB/SmolLM2-360M-Instruct` was fine-tuned with LoRA (rank 4,
alpha 8, CPU-only) to convert questions into structured JSON retrieval
instructions (topic, intent, entities, category). 468 labeled examples were
generated and split by paraphrase group into 336 training / 60 validation /
72 held-out test examples. Only 0.11% of parameters were trainable
(409,600 of 362,230,720).

Comparing the base model against the fine-tuned adapter on the 72-question
test set:

| Metric | Base model | Fine-tuned |
|---|---|---|
| Valid JSON + schema | 0% | 100% |
| Intent classification (macro-F1) | 0.000 | 0.277 |
| Entity extraction (mean F1) | 0.000 | 0.462 |

The base model essentially never produced usable structured output; the
fine-tuned adapter always did. The planner enriches retrieval queries, but
does not override the main pipeline's own hallucination-control guardrails —
it was shown to sometimes mislabel out-of-scope questions, which the
guardrails still catch correctly regardless.

## RAG evaluation

An 80-question ground-truth evaluation set was built covering all
categories, out-of-scope questions, and questions with no supporting
evidence in the corpus. On a 15-question sample, faithfulness and answer
relevancy were measured with a custom evaluator (built directly against the
local judge model, since the `ragas` library had unresolved dependency
conflicts in this environment):

| Metric | Score |
|---|---|
| Faithfulness (claims backed by retrieved evidence) | 0.94 |
| Answer relevancy (question/answer similarity) | 0.80 |

Error analysis on the full 80-question set found the main bottleneck was not
retrieval, which was largely working, but overly strict citation-checking
logic. After tuning that threshold and fixing two bugs (the system prompt's
own example sentence being echoed into unrelated answers, and a
citation-parsing bug for multi-source citations), the answer rate improved
from 40% to 64%, with no confirmed regressions.

## Known limitations

- Citation checking is word-overlap based, so it can't catch every kind of
  factual error — cited passages are always shown so answers stay
  independently verifiable.
- At least one current-regulation question (AT1/AT2 bond investment limits)
  was known to be falsely abstained even though the relevant current
  passage was retrieved — not yet root-caused.
- A handful of chunk section titles are slightly misparsed due to
  regex-based heading detection on irregularly formatted circulars.
- Category-based filtering is not yet exposed through the API or interface.

## Project structure

```
sebi-mutual-fund-intelligence/
├── data/
│   ├── raw/              # original SEBI PDFs
│   ├── processed/        # registry, chunks, embeddings, eval datasets
│   └── evaluation/
├── src/
│   └── ingestion/        # document registry builder
├── scripts/              # day-by-day pipeline scripts
│   └── dashboard/        # Streamlit app
├── models/                # saved LoRA adapter
└── notebooks/
```

## Running it

Requires Python 3.11+, Docker, and Ollama.

pip install -r requirements.txt
ollama pull qwen3:1.7b

docker start <your-qdrant-container-name>

uvicorn day20_app:app --reload --app-dir scripts

streamlit run scripts/dashboard/app.py
```
