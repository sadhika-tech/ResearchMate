---
title: ResearchMate API
emoji: 📄
colorFrom: red
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# ResearchMate — RAG API for Academic Papers

A lightweight Retrieval-Augmented Generation (RAG) API that lets you upload research
papers as PDFs and ask natural-language questions about their content, with
citation-grounded answers.

## How it works

1. **Upload** a PDF — text is extracted per page, split into overlapping chunks,
   embedded with `BAAI/bge-small-en-v1.5`, and stored in a local ChromaDB vector store.
2. **Query** with a natural language question — the question is embedded, the most
   relevant chunks are retrieved via semantic similarity, and Gemini generates an
   answer constrained strictly to that retrieved context (reducing hallucination).
3. Every answer includes **source + page citations** for the retrieved chunks.

## Architecture

- Storage is abstracted behind `DocumentStorage` and `VectorStore` interfaces, so the
  local implementations (disk + ChromaDB) can be swapped for production backends
  (S3, Qdrant/Pinecone) via config with no changes to business logic.
- Per-page chunking preserves page-level provenance for accurate citations.
- BGE embeddings use the correct query-instruction prefix per the model's requirements.
- The Gemini system prompt is explicitly designed to prevent hallucination by
  constraining answers to retrieved context.

## Tech Stack

FastAPI · Google Gemini · BAAI/bge-small-en-v1.5 · ChromaDB · PyMuPDF · LangChain (text splitting)

## Setup

\`\`\`bash
python -m venv venv
source venv/bin/activate      # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env          # add your Gemini API key
uvicorn main:app --reload
\`\`\`

Visit `http://localhost:8000/docs` for interactive API docs.

## Endpoints

- `POST /upload` — upload a PDF for indexing
- `POST /query` — ask a question, get a grounded answer with sources
- `GET /documents` — list uploaded documents

## Example

\`\`\`bash
curl -X POST http://localhost:8000/upload -F "file=@paper.pdf"

curl -X POST http://localhost:8000/query \\
  -H "Content-Type: application/json" \\
  -d '{"question": "What is the main contribution of this paper?"}'
\`\`\`