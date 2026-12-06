"""
BGE embeddings. Queries need an instruction prefix for well-calibrated
similarity search — documents don't. Handled centrally here.
"""

from fastembed import TextEmbedding

BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


class EmbeddingModel:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        self.model = TextEmbedding(model_name=model_name, threads=1)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [e.tolist() for e in self.model.embed(texts, batch_size=4)]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self.model.embed([BGE_QUERY_INSTRUCTION + text]))).tolist()