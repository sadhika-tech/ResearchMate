"""Per-page chunking so every chunk traces back to exactly one page."""

from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_pages(pages: list[dict], source: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []
    chunk_id = 0
    for page in pages:
        for text in splitter.split_text(page["text"]):
            chunks.append({
                "text": text,
                "metadata": {"source": source, "page": page["page_number"], "chunk_id": chunk_id},
            })
            chunk_id += 1
    return chunks