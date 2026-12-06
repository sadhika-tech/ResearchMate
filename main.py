"""
ResearchMate Lite — a minimal RAG API.
Run with: uvicorn main:app --reload
Docs at: http://localhost:8000/docs
"""

import uuid
import hashlib

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

from app.config import (
    get_document_storage,
    get_vector_store,
    get_embedding_model,
    get_retriever,
    get_generator,
    get_chunk_settings,
)
from app.rag.loader import load_pdf_from_bytes
from app.rag.splitter import chunk_pages

app = FastAPI(
    title="ResearchMate API",
    description="A RAG-powered API for chatting with academic PDFs, using Gemini + BGE embeddings + ChromaDB.",
    version="0.1.0",
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


@app.get("/")
def root():
    return {"status": "ok", "message": "ResearchMate API is running"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    file_bytes = await file.read()
    doc_id = hashlib.sha256(file_bytes).hexdigest()[:32]
    if doc_id in get_document_storage().list_documents():
        return {"doc_id": doc_id, "filename": file.filename, "pages_processed": 0, "chunks_created": 0, "note": "already indexed"}

    # Save raw file
    doc_storage = get_document_storage()
    doc_storage.save_document(doc_id, file_bytes, file.filename)

    # Extract, chunk, embed, store
    pages = load_pdf_from_bytes(file_bytes)
    if not pages:
        raise HTTPException(status_code=400, detail="Could not extract any text from this PDF")

    settings = get_chunk_settings()
    chunks = chunk_pages(pages, source=file.filename, **settings)

    embedding_model = get_embedding_model()
    vector_store = get_vector_store()

    texts = [c["text"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]
    for m in metadatas:
        m["doc_id"] = doc_id
    ids = [f"{doc_id}_{m['chunk_id']}" for m in metadatas]

    embeddings = embedding_model.embed_documents(texts)
    vector_store.add_documents(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

    return {
        "doc_id": doc_id,
        "filename": file.filename,
        "pages_processed": len(pages),
        "chunks_created": len(chunks),
    }


@app.post("/query", response_model=QueryResponse)
def query_documents(request: QueryRequest):
    try:
        retriever = get_retriever()
        generator = get_generator()
        retrieved_chunks = retriever.retrieve(request.question, top_k=request.top_k)
        answer = generator.generate(request.question, retrieved_chunks)
    except ValueError as err:
        raise HTTPException(status_code=500, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"Query error: {str(err)}")

    sources = [
        {"source": c["metadata"]["source"], "page": c["metadata"]["page"], "score": round(c["score"], 3)}
        for c in retrieved_chunks
    ]

    return QueryResponse(answer=answer, sources=sources)


@app.get("/documents")
def list_documents():
    doc_storage = get_document_storage()
    return {"documents": doc_storage.list_documents()}

@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    get_vector_store().delete_by_doc_id(doc_id)
    get_document_storage().delete_document(doc_id)
    return {"deleted": doc_id}


@app.delete("/documents")
def clear_all_documents():
    get_vector_store().clear_all()
    get_document_storage().clear_all()
    return {"status": "cleared"}