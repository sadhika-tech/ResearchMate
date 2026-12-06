"""Sole importer of concrete implementations. Env vars drive backend selection."""

import os
from dotenv import load_dotenv

from app.storage.document_storage import DocumentStorage, LocalDocumentStorage
from app.storage.vector_store import VectorStore, ChromaVectorStore
from app.rag.embeddings import EmbeddingModel
from app.rag.retriever import Retriever
from app.rag.generator import Generator

load_dotenv()

_embedding_model = None
_vector_store = None
_document_storage = None


def get_document_storage() -> DocumentStorage:
    global _document_storage
    if _document_storage is None:
        _document_storage = LocalDocumentStorage(os.getenv("LOCAL_STORAGE_PATH", "./data/documents"))
    return _document_storage


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = ChromaVectorStore(
            persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./data/chroma"),
            collection_name=os.getenv("CHROMA_COLLECTION_NAME", "researchmate"),
        )
    return _vector_store


def get_embedding_model() -> EmbeddingModel:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    return _embedding_model


def get_retriever() -> Retriever:
    return Retriever(vector_store=get_vector_store(), embedding_model=get_embedding_model())


def get_generator() -> Generator:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in your environment")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    return Generator(api_key=api_key, model_name=model_name)


def get_chunk_settings() -> dict:
    return {"chunk_size": int(os.getenv("CHUNK_SIZE", 1000)), "chunk_overlap": int(os.getenv("CHUNK_OVERLAP", 150))}