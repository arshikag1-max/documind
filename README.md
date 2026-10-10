# DocuMind

**A Retrieval-Augmented Generation (RAG) platform for asking questions over your own documents — with a config-driven factory pattern that makes the vector database and LLM provider swappable, plus an automated evaluation pipeline.**

> **Status:** Actively in development. Core pipeline, API, UI, upload, and evaluation are working end-to-end. See [Roadmap](#roadmap) for details.

---

## Table of Contents

1. [Overview](#overview)
2. [Problem Statement](#problem-statement)
3. [Key Features](#key-features)
4. [Architecture](#architecture)
5. [Tech Stack](#tech-stack)
6. [Project Structure](#project-structure)
7. [Getting Started](#getting-started)
8. [Configuration](#configuration)
9. [Usage](#usage)
10. [Evaluation & Results](#evaluation--results)
11. [Design Decisions](#design-decisions)
12. [Roadmap](#roadmap)
13. [Limitations](#limitations)
14. [What I Learned](#what-i-learned)
15. [Author](#author)

---

## Overview

DocuMind lets a user upload a document (`.txt` or `.pdf`) and ask questions about it. Every answer is generated **only from the uploaded document's content** via a RAG pipeline, with the retrieved source chunks shown alongside the answer — so answers can be checked rather than blindly trusted.

The project is built around a **factory pattern**: the vector store (Chroma or FAISS) and the LLM provider are both selected through a single config file, so either can be swapped without touching the rest of the code. An automated evaluation script measures answer accuracy against a hand-built test set, instead of relying on manual spot-checks.

## Problem Statement

General-purpose LLMs have three limitations when used on private or domain-specific documents:

1. **No access to private data** — they don't know the contents of a specific policy, manual, or report.
2. **Hallucination** — they can produce confident but incorrect answers.
3. **No traceability** — answers don't point back to a verifiable source.

RAG addresses this by retrieving relevant passages first and instructing the model to answer only from them. DocuMind implements this pipeline end-to-end and measures its accuracy with an automated evaluation script rather than treating "it works" as the end goal.

## Key Features

| Feature | Description | Status |
|---|---|---|
| Document upload | Upload `.txt` or `.pdf` files through the UI | Done |
| Chunking | Word-based chunking with configurable size and overlap | Done |
| Semantic search | Embedding-based retrieval with configurable top-k | Done |
| Swappable vector store | Chroma (persistent) or FAISS (in-memory), chosen via config | Done |
| LLM factory | LLM provider selected via config (currently Gemini) | Done |
| Grounded answers | Answers restricted to retrieved context; model says "I don't know" when the answer isn't present | Done |
| REST API | FastAPI backend with `/upload` and `/ask` endpoints, auto-docs at `/docs` | Done |
| Web UI | Streamlit interface for upload + chat | Done |
| Evaluation pipeline | Automated accuracy scoring against a test question set | Done |
| Additional LLM providers (OpenAI, Claude) | Extend `app/llm.py` with new branches | Planned |
| Additional vector DB (Pinecone) | Extend `app/vectorstore.py` | Planned |
| Dockerized deployment | Containerize backend + UI | Planned |

## Architecture

```
User uploads document (.txt / .pdf)
        |
        v
Text extraction (pypdf for PDFs) + word-based chunking (with overlap)
        |
        v
Embeddings (sentence-transformers: all-MiniLM-L6-v2, 384-dim, runs locally)
        |
        v
Vector store — Chroma or FAISS (selected via app/config.py)
        |
        v
User asks a question
        |
        v
Question embedded -> top-k most similar chunks retrieved
        |
        v
Prompt built: strict instruction + retrieved context + question
        |
        v
LLM (Gemini, via app/llm.py factory) generates the answer
        |
        v
FastAPI returns {answer, sources} -> shown in Streamlit UI
```

**Two phases, same as any RAG system:**
- **Ingestion** (on upload): extract text, chunk it, embed each chunk, store the vectors.
- **Query** (per question): embed the question, retrieve the closest chunks, build a grounded prompt, call the LLM.

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python 3.12 |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`), runs locally, no API cost |
| Vector stores | ChromaDB (persistent), FAISS (in-memory) — swappable via config |
| LLM | Google Gemini, called through the OpenAI-compatible endpoint |
| Backend | FastAPI + Pydantic |
| Frontend | Streamlit |
| PDF parsing | pypdf |
| Evaluation | Custom keyword-matching accuracy script |
| Tooling | Git, GitHub, python-dotenv |

## Project Structure

```
documind/
├── app/
│   ├── config.py          # VECTOR_DB, LLM_PROVIDER, TOP_K -- single source of truth
│   ├── vectorstore.py      # Factory: get_matching_chunks() picks Chroma or FAISS
│   ├── llm.py              # Factory: ask_llm() picks the LLM provider
│   ├── rag.py               # Chunking, embedding, and the ask_question() pipeline
│   ├── main.py              # FastAPI app: /, /ask, /upload
│   └── __init__.py
├── ui/
│   └── app.py                # Streamlit UI: upload a document, ask questions
├── eval/
│   ├── test_questions.py     # Question + expected-keyword pairs
│   └── run_eval.py           # Runs all test questions, reports accuracy
├── experiments/              # Day-by-day learning scripts (kept for the learning trail)
├── docs/
│   ├── sample_data/notes.txt # Sample HR-policy-style document used for testing
│   └── learning_log.md       # Daily log of what was built and learned
├── data/                     # Chroma's on-disk index (gitignored)
├── .env                      # API keys (gitignored)
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites
- Python 3.12
- Git
- A Gemini API key ([Google AI Studio](https://aistudio.google.com/) has a free tier)

### Installation

```bash
git clone https://github.com/arshikag1-max/documind.git
cd documind

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
```

Create a `.env` file in the project root:
```
GEMINI_API_KEY=your-key-here
```

### Running the project

Two terminals are needed -- the backend and the UI run separately.

**Terminal 1 -- backend:**
```bash
uvicorn app.main:app --reload
```
Visit `http://127.0.0.1:8000/docs` to test the API directly via Swagger UI.

**Terminal 2 -- UI:**
```bash
streamlit run ui/app.py
```
This opens the chat interface in the browser (`http://localhost:8501`).

## Configuration

All swappable behavior lives in `app/config.py`:

```python
VECTOR_DB = "chroma"      # "chroma" or "faiss"
TOP_K = 2                 # number of chunks retrieved per question
LLM_PROVIDER = "gemini"   # currently only "gemini" is implemented
```

Changing `VECTOR_DB` from `"chroma"` to `"faiss"` (or back) requires no other code changes -- this was verified by running the same question against both and getting equivalent answers (see [Design Decisions](#design-decisions)).

## Usage

1. Start both servers (see above).
2. In the Streamlit UI, optionally upload a `.txt` or `.pdf` file and click **Process document**. If no file is uploaded, a sample HR-policy document is loaded by default.
3. Type a question and click **Ask**.
4. The answer appears along with the source chunks it was derived from.
5. Ask something not covered by the document -- the model responds "I don't know based on the documents" instead of guessing.

## Evaluation & Results

A 5-question test set (`eval/test_questions.py`) checks whether each answer contains an expected keyword, and `eval/run_eval.py` reports overall accuracy.

```bash
python eval/run_eval.py
```

**Results on the sample document:**

| Configuration | Chunk Size | TOP_K | Accuracy |
|---|---|---|---|
| Baseline | 40 words | 2 | 100% (5/5) |
| Lower TOP_K | 40 words | 1 | 100% (5/5) |
| Higher TOP_K | 40 words | 3 | 100% (5/5) |

**Observation:** varying `TOP_K` made no measurable difference on this small test set -- the source document is short enough that the correct chunk is ranked first regardless of k. This is a useful negative result: it shows the limits of testing with a small document and a 5-question set, and that `TOP_K` would likely matter more on a longer, more varied document. Chunk-size experiments (smaller/larger chunks) are the next planned step.

**Vector store parity:** the same questions were run against both Chroma and FAISS; both returned equivalent answers, confirming the factory pattern in `app/vectorstore.py` makes the two backends truly interchangeable.

## Design Decisions

| Decision | Reasoning |
|---|---|
| Factory pattern for vector store and LLM (`app/vectorstore.py`, `app/llm.py`) | Switching providers requires changing one line in `config.py`, not the calling code -- verified directly by swapping Chroma/FAISS and getting the same answers |
| Chroma **and** FAISS, not just one | Chroma is persistent and simple to query; FAISS is in-memory and shows the lower-level mechanics (manual index lookup) -- useful to understand both |
| sentence-transformers for embeddings | Runs locally, no API cost or key needed, good enough quality for a document of this size |
| Word-based chunking with overlap | Simple to implement and reason about; the overlap reduces (but doesn't eliminate) information being split across chunk boundaries -- observed directly during testing |
| Temperature = 0 for the LLM | Answers should be grounded and repeatable, not creative |
| Strict "answer only from context" prompt | Reduces hallucination; verified by asking a question with no answer in the document and getting "I don't know" |
| FastAPI before the UI | The UI is a thin client over the API -- building the API first meant the UI only had to call one already-working endpoint |

## Roadmap

- [x] Environment, Git/GitHub setup
- [x] First LLM API call
- [x] Embeddings and similarity search (from scratch, then with sentence-transformers)
- [x] Chunking + Chroma vector store
- [x] First end-to-end RAG pipeline
- [x] Reusable `ask_question()` function
- [x] FAISS as a second vector store
- [x] Config-driven factory pattern for vector store and LLM
- [x] FastAPI backend (`/ask`, `/upload`)
- [x] Streamlit UI with document upload
- [x] PDF upload support
- [x] Automated evaluation script with accuracy scoring
- [ ] Larger / more diverse evaluation set + chunk-size experiments
- [ ] Additional LLM provider (OpenAI or Claude) added to the factory
- [ ] Pinecone as a third vector store option
- [ ] Dockerized deployment

## Limitations

- Chunking is word-count based, not sentence-aware -- a chunk boundary can split a sentence mid-way, occasionally cutting off a detail (observed directly during testing with a recipe document).
- The evaluation set is small (5 questions on one short document); results may not generalize to longer, more complex documents.
- Only one LLM provider (Gemini) is implemented so far; the factory pattern supports more but they aren't built yet.
- Gemini's free tier has a daily request quota, which limits how many evaluation runs can be done in a day.
- Chroma's on-disk index isn't automatically cleared when a new document is uploaded in the same session unless the app restarts or the index is reset -- something to handle explicitly before this goes further than a demo.

## What I Learned

- How embeddings turn text into vectors, and how cosine similarity (and FAISS's L2 distance) measure "closeness in meaning."
- Why RAG reduces hallucination: grounding answers in retrieved context, with an explicit "say I don't know" instruction, and verifying it with an adversarial test question.
- The value of a factory pattern: swapping an entire vector store or LLM provider by changing one config value, with no changes to the calling code.
- That `.env` variables aren't loaded automatically outside of the entry point where `load_dotenv()` is called -- a real bug I hit and fixed when the evaluation script couldn't find the API key.
- That evaluation sets must be kept in sync with the underlying data -- a test failed once not because of a system bug, but because I'd edited the source document and forgotten to update the expected answer.
- That free-tier APIs impose real constraints (rate limits) that have to be designed around, not just ignored.

## Author

**Arshika Gupta**
GitHub: [@arshikag1-max](https://github.com/arshikag1-max)

---

*This is a self-directed learning and portfolio project, built and documented day by day (see `docs/learning_log.md` for the full trail).*