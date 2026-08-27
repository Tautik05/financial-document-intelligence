# Financial Document Intelligence

A production-oriented RAG system for financial PDF reports that enables users to upload documents, ask questions, and receive grounded answers with source attribution.

The system uses structure-aware PDF processing, BGE embeddings, Pinecone retrieval, Gemini generation, PostgreSQL document metadata, Supabase Storage, and a responsive web interface.

## Overview

Financial reports contain important information in sections, tables, headings, footnotes, and numerical disclosures. Flattening a report into plain text can lose information before retrieval even begins.

This project therefore preserves document structure before chunking and embedding.

## Pipeline

```text
PDF → Structure-Aware Parsing → Chunking → BGE → Pinecone → Gemini
```

The application supports:

- Financial PDF upload
- Structure-aware parsing and chunking
- Semantic vector retrieval
- Per-document Pinecone namespaces
- Grounded Gemini answers
- Source/page attribution
- PostgreSQL document lifecycle tracking
- Supabase PDF storage
- Responsive web UI
- FastAPI REST API

## Architecture

### Document ingestion

```text
PDF
 ↓
Supabase Storage
 ↓
PDF Parser
 ↓
Structure Analyzer
 ↓
Structure-Aware Chunker
 ↓
BGE Embeddings
 ↓
Pinecone
 ↓
READY
```

### Question answering

```text
User Question
 ↓
BGE Query Embedding
 ↓
Pinecone
 ↓
Document-Specific Namespace
 ↓
Relevant Chunks
 ↓
Gemini
 ↓
Grounded Answer + Sources
```

Each document receives a unique UUID.

The same `document_id` connects:

- PostgreSQL metadata
- Supabase Storage
- Pinecone namespace

This keeps retrieval isolated between uploaded documents.

## Structure-Aware Processing

An early test using an approximately 84-page Microsoft annual report produced only 1 LangChain Document.

This exposed an important problem:

> Embeddings cannot recover information that was lost during preprocessing.

The parser was therefore redesigned to preserve:

- headings
- subheadings
- paragraphs
- tables
- section hierarchy
- page information

An early validation produced:

```text
1,018 structured elements

944 paragraphs
74 tables

 ↓

231 structure-aware chunks
```

Chunk validation produced 0 detected structural violations on that validation document.

## Retrieval

The production system uses dense semantic retrieval with BGE embeddings and Pinecone.

The same embedding model handles both:

- document chunk embeddings
- user query embeddings

The BGE model is lazily initialized and cached within the backend process, so it is not repeatedly loaded for every document or question.

## Retrieval Experiments

I evaluated alternative retrieval strategies instead of assuming that a more complex RAG architecture would perform better.

### Dense Retrieval

```text
BGE → Pinecone → Top-K chunks
```

This became the production retrieval approach.

### Hybrid Retrieval

I also evaluated:

```text
Dense Retrieval + BM25 → Reciprocal Rank Fusion (RRF)
```

On a 30-query financial QA benchmark:

| Method | Hit@5 |
| --- | ---: |
| Dense Vector Retrieval | 93.3% |
| Hybrid BM25 + Dense + RRF | 73.3% |

Dense retrieval performed significantly better on the evaluation set, so the simpler architecture was retained.

### Cross-Encoder Reranking

CrossEncoder reranking was also experimented with after dense retrieval.

It was not retained in the final pipeline because the production system prioritizes measured performance and simplicity.

The experimental `hybrid.py` and `reranker.py` implementations remain in the repository as legacy experimental code.

## Grounded Generation

Retrieved chunks are passed to Gemini as context.

The response contains both the generated answer and source metadata.

Example source information:

- page number
- section
- source filename
- retrieval rank

For example, when asked:

> How much additional share repurchase program did the company's Board of Directors authorize in April 2025?

The system correctly returned:

> $70.0 billion

and retrieved supporting context from the relevant financial-report pages.

The system was also tested with unsupported questions such as:

> What will Alphabet's revenue be in 2030?

Instead of inventing a number, it indicated that the provided document context did not contain that information.

## Validation

The PDF pipeline has been tested across financial reports from multiple companies and regions, including:

- Adobe
- Alphabet
- Infosys
- HDFC
- Larsen & Toubro
- Google
- HDFC quarterly filings

The validation set includes both US and Indian financial reports and both annual and quarterly filings.

This broader validation was introduced after an earlier version relied heavily on a single Microsoft annual report.

A formal multi-document retrieval benchmark is planned as a future improvement.

## Why PDF Only?

An earlier implementation attempted to support both PDF and DOCX.

However, PDF and DOCX represent document structure very differently. Trying to force both formats through the same structural pipeline introduced unnecessary complexity and made reliable validation harder.

The project therefore focuses specifically on financial PDFs, which also matches the dominant format for financial filings.

## Document Lifecycle

Documents are tracked in PostgreSQL using explicit states:

```text
PROCESSING → READY
```

If ingestion fails:

```text
PROCESSING → FAILED
```

Deletion states are also supported:

```text
READY → DELETING → DELETED
```

Stored metadata includes:

- `document_id`
- filename
- storage key
- status
- creation time
- expiration time
- deletion time

## Tech Stack

### Backend

- Python
- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy
- Alembic

### Document Processing

- PyMuPDF
- Custom structure analysis
- Custom structure-aware chunking

### Embeddings

- BGE
- Sentence Transformers
- PyTorch

### Retrieval

- Pinecone
- LangChain Core
- Dense vector retrieval

### Generation

- Google Gemini
- LangChain Google GenAI

### Storage

- PostgreSQL
- Supabase Storage

### Frontend

- HTML
- JavaScript
- Tailwind CSS

## Project Structure

```text
financial-document-intelligence/
├── alembic/
│   └── versions/
├── app/
│   ├── database/
│   │   ├── connection.py
│   │   └── models.py
│   ├── embeddings/
│   │   └── pdf_embeddings.py
│   ├── generation/
│   │   ├── llm.py
│   │   ├── prompts.py
│   │   └── rag_chain.py
│   ├── ingestion/
│   │   ├── pdf_parser.py
│   │   ├── structure_analyzer.py
│   │   └── pdf_chunker.py
│   ├── retrieval/
│   │   ├── vector_store.py
│   │   ├── hybrid.py
│   │   └── reranker.py
│   ├── schemas/
│   │   └── document.py
│   ├── services/
│   │   └── document_service.py
│   ├── storage/
│   │   └── pdf_storage.py
│   ├── config.py
│   └── main.py
├── data/
│   ├── evaluation/
│   └── raw/
├── frontend/
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

`hybrid.py` and `reranker.py` are retained for documenting retrieval experiments but are not part of the production retrieval path.

## API

The backend is exposed through FastAPI.

### Health

```http
GET /health
```

### Upload Document

```http
POST /api/documents
```

Uploads and processes a financial PDF.

### Query Document

```http
POST /api/documents/{document_id}/query
```

Example request:

```json
{
  "question": "What was the company's revenue?"
}
```

Returns the grounded answer and retrieved sources.

### Document Metadata

```http
GET /api/documents/{document_id}
```

Returns document status and lifecycle metadata.

### Interactive API Documentation

When running locally:

<http://127.0.0.1:8000/docs>

FastAPI automatically generates the interactive Swagger/OpenAPI interface.

## Frontend

The application includes a responsive web interface for:

- uploading financial PDFs
- monitoring document readiness
- asking questions
- viewing generated answers
- viewing source pages and sections

Built with:

- HTML + JavaScript + Tailwind CSS

The interface is designed for both desktop and mobile screens.

## Local Setup

### 1. Clone

```bash
git clone https://github.com/Tautik05/financial-document-intelligence.git
cd financial-document-intelligence
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file containing the required credentials for:

- PostgreSQL
- Supabase
- Pinecone
- Google Gemini

The `.env` file is excluded from Git.

### 4. Run

```bash
uvicorn app.main:app --reload
```

Application:

<http://127.0.0.1:8000>

API documentation:

<http://127.0.0.1:8000/docs>

## Requirements

The repository contains a project-specific `requirements.txt` containing only dependencies required by the current application.

Experimental dependencies used exclusively by the legacy BM25/hybrid and CrossEncoder experiments are intentionally excluded.

The project also excludes credentials and environment variables from version control.

## Current Status

### Completed

- [x] Structure-aware PDF parsing
- [x] Structure-aware chunking
- [x] Chunk validation
- [x] BGE embeddings
- [x] Pinecone retrieval
- [x] Retrieval benchmarking
- [x] Gemini grounded generation
- [x] PostgreSQL document lifecycle
- [x] Supabase Storage
- [x] FastAPI backend
- [x] Document upload API
- [x] Document query API
- [x] Document metadata API
- [x] Responsive frontend
- [x] Cross-company validation
- [x] Production dependency list

### Planned

- [ ] Deploy the application
- [ ] Formal multi-document retrieval evaluation
- [ ] Add evaluation results to the project
- [ ] Further production validation

## Engineering Decisions

This project intentionally favors evidence-driven engineering over architectural complexity.

Key decisions:

- Preserve document structure before embedding
- Use per-document Pinecone namespaces
- Use dense retrieval after hybrid retrieval performed worse
- Keep CrossEncoder reranking as experimental code
- Specialize the ingestion pipeline for financial PDFs
- Cache the BGE model within the backend process
- Ground Gemini responses in retrieved document context
- Validate across multiple companies rather than optimizing for one report

The goal is not to build the most complicated RAG system.

The goal is to build a reliable financial document intelligence system backed by measurable engineering decisions.

## Author

Built as an AI/ML engineering portfolio project focused on:

RAG • Information Retrieval • Document Intelligence • LLM Applications • Machine Learning Engineering
