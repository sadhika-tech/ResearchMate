# ResearchMate: RAG App for Academic Papers

![ResearchMate UI](docs/image.png)

A full-stack Retrieval-Augmented Generation (RAG) app. Upload research papers as PDFs and ask natural-language questions about them. Answers are generated from the retrieved passages and come with source and page citations.

**Live demo:** https://researchmate-1-gbpo.onrender.com
**API docs:** https://researchmate-fp3v.onrender.com/docs

> Hosted on Render's free tier. The first request after idle can take 30 to 60 seconds to wake the backend, and uploaded files are cleared on restart.

## How it works

1. **Upload:** text is extracted per page (PyMuPDF), split into overlapping chunks (LangChain), embedded with `BAAI/bge-small-en-v1.5` (FastEmbed, ONNX), and stored in ChromaDB.
2. **Query:** the question is embedded, the most similar chunks are retrieved by vector search, and Gemini generates an answer from that context only.
3. **Citations:** every answer shows the source file and page of the retrieved chunks.

## Architecture

```
React (Vite)  ->  FastAPI  ->  PyMuPDF -> chunking -> FastEmbed (BGE) -> ChromaDB
                     |                                                      |
                     +------------- retrieval <-----------------------------+
                     |
                  Gemini (answer generation)
```

- **Storage abstraction:** `DocumentStorage` and `VectorStore` are interfaces. The local implementations (disk, ChromaDB) can be swapped for S3 or Qdrant through config without changing business logic.
- **Per-page chunking:** every chunk maps to exactly one page, which keeps citations accurate.
- **BGE query prefix:** queries use the instruction prefix the model expects, which improves retrieval quality.
- **Reducing hallucination:** the model only sees retrieved chunks, and the system prompt tells it to answer from them or say it doesn't know. This lowers the risk but doesn't guarantee grounding. Automated faithfulness checks are a planned improvement.
- **Lightweight embeddings:** FastEmbed (ONNX) is used instead of PyTorch-based sentence-transformers, so the app fits in 512MB of RAM.

## Tech stack

**Backend:** Python, FastAPI, LangChain (text splitters), FastEmbed (`bge-small-en-v1.5`), ChromaDB, PyMuPDF, Google Gemini API
**Frontend:** React, Vite, Axios
**Deployment:** Render (Web Service + Static Site)

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload and index a PDF |
| POST | `/query` | Ask a question, get an answer with sources |
| GET | `/documents` | List uploaded documents |
| DELETE | `/documents/{doc_id}` | Delete one document and its vectors |
| DELETE | `/documents` | Clear all documents |

## Run locally

**Backend** (from the repo root):

```bash
python -m venv venv
venv\Scripts\activate           # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# add your Gemini API key to .env
python -m uvicorn main:app --reload
```

API docs at `http://localhost:8000/docs`.

**Frontend** (new terminal):

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | backend | Gemini API key |
| `GEMINI_MODEL` | backend | Model name (optional) |
| `CORS_ORIGINS` | backend | Comma-separated allowed frontend URLs |
| `VITE_API_BASE` | frontend | Backend URL (no trailing slash) |

## Example

```bash
curl -X POST http://localhost:8000/upload -F "file=@paper.pdf"

curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main contribution of this paper?"}'
```

## Limitations and future work

- Scanned (image-only) PDFs aren't supported because there is no OCR.
- Free-tier hosting has an ephemeral disk, so documents don't persist across restarts.
- Planned: faithfulness evaluation (RAGAS or an LLM-as-judge), hybrid search (BM25 + vector), cross-encoder reranking, persistent storage (S3 + Qdrant), and user authentication.