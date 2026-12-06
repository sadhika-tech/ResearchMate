from app.rag.embeddings import EmbeddingModel
from app.storage.vector_store import VectorStore


class Retriever:
    def __init__(self, vector_store: VectorStore, embedding_model: EmbeddingModel):
        self.vector_store = vector_store
        self.embedding_model = embedding_model

    def retrieve(self, query: str, top_k: int = 5, max_per_page: int = 2) -> list[dict]:
        query_embedding = self.embedding_model.embed_query(query)
        candidates = self.vector_store.query(query_embedding=query_embedding, top_k=top_k * 4)

        seen, per_page, results = set(), {}, []
        for c in candidates:
            text_key = c["text"].strip()
            page_key = (c["metadata"]["source"], c["metadata"]["page"])
            if text_key in seen or per_page.get(page_key, 0) >= max_per_page:
                continue
            seen.add(text_key)
            per_page[page_key] = per_page.get(page_key, 0) + 1
            results.append(c)
            if len(results) == top_k:
                break
        return results