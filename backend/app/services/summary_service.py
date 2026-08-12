import logging

from app.services.embedding_service import embed_texts
from app.services.llm_service import complete
from app.services.vector_service import search


logger = logging.getLogger(__name__)

MAP_SYSTEM = (
    "You are Contextra's document summarizer. Summarize only the document excerpt supplied by "
    "the user. Do not invent an example document, add outside knowledge, or claim an excerpt is "
    "missing when text is provided. Return 1–2 factual sentences."
)
REDUCE_SYSTEM = (
    "You are Contextra's document summarizer. Write a concise final summary using only the "
    "retrieved document excerpts and their partial summaries below. Do not invent facts or use "
    "general knowledge. If the excerpts do not support a detail, leave it out."
)


def _excerpt_prompt(chunk: dict) -> str:
    return (
        f"Retrieved document excerpt — Page {chunk['page_number']}, Chunk {chunk['chunk_index']}:\n"
        f"---\n{chunk['text']}\n---"
    )


def summarize_document(document_id: str) -> str:
    # Use several neutral views to retrieve representative document chunks before map/reduce generation.
    prompts = ["document overview", "main findings", "methodology and conclusions"]
    seen: dict[int, dict] = {}
    for prompt in prompts:
        for chunk in search(document_id, embed_texts([prompt])[0], 4):
            seen.setdefault(chunk["chunk_index"], chunk)
    chunks = list(seen.values())
    logger.info(
        "Summary retrieval document_id=%s chunks=%d pages=%s chunk_indexes=%s",
        document_id,
        len(chunks),
        [chunk["page_number"] for chunk in chunks],
        [chunk["chunk_index"] for chunk in chunks],
    )
    if not chunks:
        logger.info("Summary skipped document_id=%s because retrieval returned no chunks", document_id)
        return "No document content is available for summarization."

    partials: list[tuple[dict, str]] = []
    for chunk in chunks:
        map_prompt = _excerpt_prompt(chunk)
        logger.debug(
            "Summary map input document_id=%s chunk_index=%s text_length=%d",
            document_id,
            chunk["chunk_index"],
            len(chunk["text"]),
        )
        partial = complete(MAP_SYSTEM, map_prompt, max_tokens=250).strip()
        if partial:
            partials.append((chunk, partial))

    if not partials:
        logger.info("Summary skipped document_id=%s because map stage returned no summaries", document_id)
        return "No document content is available for summarization."

    excerpt_context = "\n\n".join(_excerpt_prompt(chunk) for chunk in chunks)
    partial_context = "\n".join(
        f"[Page {chunk['page_number']}, Chunk {chunk['chunk_index']}] {partial}"
        for chunk, partial in partials
    )
    reduce_prompt = f"Retrieved document excerpts:\n{excerpt_context}\n\nPartial summaries:\n{partial_context}"
    logger.info(
        "Summary reduce input document_id=%s map_outputs=%d excerpt_context_length=%d reduce_context_length=%d",
        document_id,
        len(partials),
        len(excerpt_context),
        len(reduce_prompt),
    )
    return complete(REDUCE_SYSTEM, reduce_prompt, max_tokens=700)
