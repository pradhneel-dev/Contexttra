from __future__ import annotations


def chunk_pages(pages: list[dict], chunk_size: int = 650, overlap: int = 100) -> list[dict]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Chunk overlap must be non-negative and smaller than chunk size.")
    chunks: list[dict] = []
    index = 0
    step = chunk_size - overlap
    for page in pages:
        words = page["text"].split()
        for start in range(0, len(words), step):
            text = " ".join(words[start : start + chunk_size]).strip()
            if not text:
                continue
            chunks.append({"page_number": page["page_number"], "chunk_index": index, "text": text})
            index += 1
            if start + chunk_size >= len(words):
                break
    return chunks
