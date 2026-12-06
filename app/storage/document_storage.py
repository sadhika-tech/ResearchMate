from abc import ABC, abstractmethod
from pathlib import Path


class DocumentStorage(ABC):
    @abstractmethod
    def save_document(self, doc_id: str, file_bytes: bytes, filename: str | None = None) -> str:
        raise NotImplementedError

    @abstractmethod
    def list_documents(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def delete_document(self, doc_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def clear_all(self) -> None:
        raise NotImplementedError


class LocalDocumentStorage(DocumentStorage):
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save_document(self, doc_id: str, file_bytes: bytes, filename: str | None = None) -> str:
        path = self.base_path / f"{doc_id}.pdf"
        path.write_bytes(file_bytes)
        return str(path)

    def list_documents(self) -> list[str]:
        return [p.stem for p in self.base_path.glob("*.pdf")]

    def delete_document(self, doc_id: str) -> None:
        path = self.base_path / f"{doc_id}.pdf"
        if path.exists():
            path.unlink()

    def clear_all(self) -> None:
        for p in self.base_path.glob("*.pdf"):
            p.unlink()