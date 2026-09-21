# DocuMind

**A multi-provider RAG (Retrieval-Augmented Generation) platform for asking questions over your own documents, with built-in benchmarking of LLMs, embedding models, vector databases and prompts.**

> **Status:** Work in progress. See the [Roadmap](#roadmap) for what is done and what is planned.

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
10. [Evaluation & Benchmarks](#evaluation--benchmarks)
11. [Design Decisions](#design-decisions)
12. [Roadmap](#roadmap)
13. [Limitations](#limitations)
14. [What I Learned](#what-i-learned)
15. [Author](#author)

---

## Overview

DocuMind lets a user upload documents (PDF, DOCX, TXT) and chat with them. Every answer is generated **only from the uploaded documents** and includes **source citations** (file name and page), so answers can be verified.

Beyond a basic document Q&A tool, DocuMind is designed as a **benchmarking platform**: the LLM, embedding model, vector database and prompt version can each be swapped through configuration, and an evaluation module compares the resulting combinations on accuracy, latency and cost.

## Problem Statement

General-purpose LLMs have three limitations when used on private or domain-specific documents:

1. **No access to private data.** They do not know the contents of a company policy, a manual or a contract.
2. **Hallucination.** They can produce confident but incorrect answers.
3. **No traceability.** Answers usually do not point to a verifiable source.

RAG addresses these by retrieving relevant passages first and instructing the model to answer only from them. However, teams then face many design choices (which LLM, which vector store, which chunk size, which prompt). DocuMind makes these choices **measurable** instead of guesswork.

## Key Features

| Feature | Description | Status |
|---|---|---|
| Document ingestion | Load, clean and chunk PDF/DOCX/TXT with metadata | Planned |
| Semantic search | Embedding-based retrieval with top-k control | Planned |
| Multi-LLM support | Switch between Gemini, OpenAI and Claude through config | In progress |
| Multi-vector-DB support | FAISS (local), Chroma (persistent), Pinecone (managed) | Planned |
| Multiple embedding models | Hosted (OpenAI) and open-source (sentence-transformers) | Planned |
| Versioned prompts | Basic, chain-of-thought and strict-citation prompts | Planned |
| Cited answers | Every answer lists source file and page | Planned |
| REST API | FastAPI backend with Swagger docs | Planned |
| Web UI | Streamlit chat interface with provider selection | Planned |
| Evaluation module | Retrieval hit-rate, answer accuracy, latency, cost | Planned |
| Containerised deployment | Dockerfile and hosted demo | Planned |

## Architecture

```mermaid
flowchart TD
    A[Upload PDF / DOCX / TXT] --> B[Ingestion: load, clean, chunk]
    B --> C[Embedding model]
    C --> D[(Vector store: FAISS / Chroma / Pinecone)]

    Q[User question] --> E[Embed question]
    E --> F[Retriever: top-k similarity search]
    D --> F
    F --> G[Prompt builder: context + question]
    G --> H[LLM: Gemini / OpenAI / Claude]
    H --> I[Answer with source citations]

    I --> J[FastAPI]
    J --> K[Streamlit UI]
    J --> L[Evaluation module]
```

**Two phases:**

- **Ingestion (run once per document):** documents are split into overlapping chunks, each chunk is converted into an embedding vector, and the vectors are stored together with metadata (file name, page).
- **Query (run per question):** the question is embedded, the most similar chunks are retrieved, a prompt is built that restricts the model to the retrieved context, and the LLM produces a cited answer.

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python 3.12 |
| Ingestion and chunking | LlamaIndex |
| RAG orchestration, prompts | LangChain |
| LLMs | Google Gemini, OpenAI, Anthropic Claude |
| Embeddings | sentence-transformers (open source), OpenAI embeddings |
| Vector databases | FAISS, Chroma, Pinecone |
| Backend | FastAPI, Pydantic |
| Frontend | Streamlit |
| Evaluation | RAGAS, pandas |
| Tooling | Git, Docker, pytest, python-dotenv |

## Project Structure

```
documind/
├── app/                      # Application code
│   ├── config.py             # Provider and parameter selection
│   ├── ingestion.py          # Document loading and chunking
│   ├── embeddings.py         # Embedding model factory
│   ├── vectorstores.py       # Vector store factory
│   ├── llm.py                # LLM factory
│   ├── chains.py             # RAG chain
│   ├── main.py               # FastAPI application
│   └── prompts/              # Versioned prompt templates
├── experiments/              # Small learning scripts and prototypes
│   ├── llm_api_quickstart.py
│   └── embeddings_similarity_demo.py
├── eval/                     # Test questions and evaluation scripts
├── ui/                       # Streamlit interface
├── docs/                     # Design notes and learning log
├── tests/
├── .env.example              # Required environment variables (no secrets)
├── requirements.txt
├── Dockerfile
└── README.md
```

> Some folders are created as the corresponding roadmap phase is completed.

## Getting Started

### Prerequisites

- Python 3.11 or 3.12
- Git
- An API key for at least one LLM provider (Google AI Studio offers a free tier)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/documind.git
cd documind

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
copy .env.example .env         # Windows
# cp .env.example .env         # macOS / Linux
# then open .env and add your API key
```

### Verify the setup

```bash
python experiments/llm_api_quickstart.py
```

If a model answer is printed, the environment and API key are configured correctly.

## Configuration

Secrets live in `.env` (never committed). See `.env.example`.

```
GEMINI_API_KEY=your-key-here
# OPENAI_API_KEY=...
# ANTHROPIC_API_KEY=...
# PINECONE_API_KEY=...
```

Planned runtime options (set in `app/config.py` or through the UI):

| Option | Values |
|---|---|
| `VECTOR_DB` | `faiss`, `chroma`, `pinecone` |
| `EMBEDDING` | `openai`, `hf` |
| `LLM` | `gemini`, `openai`, `claude` |
| `PROMPT_VERSION` | `v1_basic`, `v2_cot`, `v3_strict_citation` |
| `TOP_K` | integer (default 4) |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | integers (default 800 / 100) |

> Model names change frequently. If a provider returns a `404 model not found` error, update the model name in the configuration.

## Usage

The usage section will be completed as the API and UI are built. Planned flow:

```bash
# Start the backend
uvicorn app.main:app --reload

# Start the UI
streamlit run ui/streamlit_app.py
```

1. Upload a document from the sidebar.
2. Choose the LLM, embedding model, vector store and prompt version.
3. Ask a question and review the answer together with its sources.

## Evaluation & Benchmarks

A test set of 30 to 50 questions with expected answers is used to compare configurations.

**Metrics**

| Metric | Meaning |
|---|---|
| Retrieval hit-rate | Whether the correct passage appears in the top-k results |
| Answer accuracy | Whether the final answer matches the expected answer |
| Faithfulness | Whether the answer is supported by the retrieved context (RAGAS) |
| Latency | Average seconds per query |
| Cost | Estimated cost per query |

**Results** *(to be filled in after evaluation runs; no figures are reported until they are measured)*

| Vector DB | Embedding | LLM | Prompt | Hit-rate | Accuracy | Latency (s) | Cost / query |
|---|---|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

**Retrieval improvement experiments** *(each measured before and after)*

| Experiment | Before | After | Notes |
|---|---|---|---|
| Chunk size 500 vs 800 vs 1200 | TBD | TBD | |
| Top-k 3 vs 5 vs 8 | TBD | TBD | |
| Hybrid search (BM25 + vector) | TBD | TBD | |
| Reranking | TBD | TBD | |

## Design Decisions

| Decision | Reasoning |
|---|---|
| Factory pattern for LLMs, embeddings and vector stores | Providers can be swapped by configuration, which makes fair comparison possible and avoids vendor lock-in |
| LlamaIndex for ingestion, LangChain for the chain | LlamaIndex has strong document loaders and node parsers; LangChain has flexible prompt and chain composition |
| Three vector databases | FAISS is a fast local baseline, Chroma adds persistence and metadata filtering, Pinecone represents a managed, scalable service |
| Open-source and hosted embeddings | Allows a cost-free local option and a quality comparison with a hosted model |
| Separate index per (vector store, embedding) pair | Embedding dimensions differ (for example 384 vs 1536), so indexes are not interchangeable |
| Temperature set to 0 | Answers should be deterministic and grounded, not creative |
| Strict-citation prompt | Reduces hallucination by forcing "I don't know" when the context lacks the answer |
| Free-tier Gemini used during development | Keeps development cost at zero; the provider layer allows adding paid models later |

## Roadmap

- [x] **Phase 0:** Environment, virtual environment, Git and GitHub set up
- [x] **Phase 1:** First LLM API call (`experiments/llm_api_quickstart.py`)
- [ ] **Phase 2:** Embeddings and similarity search demo
- [ ] **Phase 3:** Chunking and first vector store (Chroma)
- [ ] **Phase 4:** End-to-end RAG on a PDF (first working demo)
- [ ] **Phase 5:** LangChain chain and versioned prompts
- [ ] **Phase 6:** FAISS, Pinecone and additional LLM providers
- [ ] **Phase 7:** FastAPI backend and Streamlit UI
- [ ] **Phase 8:** Evaluation module and benchmark results
- [ ] **Phase 9:** Docker, deployment, demo video

## Limitations

*(to be updated as the project develops; expected areas)*

- Scanned PDFs and complex tables may extract poorly without OCR or specialised parsing.
- Free-tier LLM APIs have rate limits and model availability can change.
- Answer quality depends heavily on chunking and retrieval settings.
- Evaluation quality depends on the size and quality of the hand-made test set.

## What I Learned

*(updated after each phase; example entries)*

- Reading error messages carefully: a `404` from the API pointed directly at a deprecated model name.
- Keeping secrets out of version control using `.env` and `.gitignore`.
- Why RAG grounds model answers in retrieved context.

## Author

**Arshika Gupta**
GitHub: [@arshikag1-max](https://github.com/arshikag1-max)

---

*This project is a self-directed learning and portfolio project.*