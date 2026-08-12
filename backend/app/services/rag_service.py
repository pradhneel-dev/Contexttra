import re

from app.config import get_settings
from app.services.embedding_service import embed_texts
from app.services.llm_service import complete
from app.services.vector_service import search


def is_broad_question(question: str) -> bool:
    """Identify requests that explicitly ask to cover a document-wide set of items."""
    normalized = question.lower()
    return bool(re.search(r"\b(all|every|throughout|document-wide|entire|whole)\b", normalized)) or "summarize all" in normalized


def broad_queries(question: str) -> list[str]:
    """Use task-specific semantic views rather than only one local nearest-neighbor region."""
    normalized = question.lower()
    queries = [question]
    if "sql" in normalized or "query" in normalized:
        queries.extend([
            "SQL statements and database queries including SELECT, INSERT, UPDATE, DELETE",
            "SQL schema definition queries including CREATE TABLE, ALTER TABLE, and constraints",
            "SQL joins, nested queries, aggregate queries, and database operations",
        ])
    elif "constraint" in normalized or "key" in normalized:
        queries.extend([
            "database constraints including primary key, foreign key, unique, check, and not null",
            "table definitions and relational integrity constraints",
        ])
    elif "operation" in normalized:
        queries.extend([
            "database operations including schema definition, insertion, update, deletion, and retrieval",
            "SQL statements used in the assignment",
        ])
    else:
        queries.append(f"document-wide coverage for: {question}")
    return list(dict.fromkeys(queries))


def _eligible(sources: list[dict], threshold: float) -> list[dict]:
    return [source for source in sources if source.get("_score", 1.0) >= threshold]


def _diverse_sources(sources: list[dict], max_sources: int) -> list[dict]:
    """Keep the strongest result per page first, then fill remaining capacity by score."""
    merged: dict[int, dict] = {}
    for source in sources:
        index = source["chunk_index"]
        if index not in merged or source.get("_score", 0) > merged[index].get("_score", 0):
            merged[index] = source
    ranked = sorted(merged.values(), key=lambda item: item.get("_score", 0), reverse=True)
    selected: list[dict] = []
    pages: set[int] = set()
    for source in ranked:
        if source["page_number"] not in pages:
            selected.append(source)
            pages.add(source["page_number"])
        if len(selected) == max_sources:
            return sorted(selected, key=lambda item: (item["page_number"], item["chunk_index"]))
    for source in ranked:
        if source not in selected:
            selected.append(source)
        if len(selected) == max_sources:
            break
    return sorted(selected, key=lambda item: (item["page_number"], item["chunk_index"]))


def answer_question(document_id: str, question: str) -> tuple[str, list[dict]]:
    settings = get_settings()
    if is_broad_question(question):
        query_vectors = embed_texts(broad_queries(question))
        candidates = [
            source
            for vector in query_vectors
            for source in search(document_id, vector, settings.broad_retrieval_per_query)
        ]
        sources = _diverse_sources(_eligible(candidates, settings.min_retrieval_score), settings.broad_max_sources)
    else:
        sources = _eligible(search(document_id, embed_texts([question])[0], settings.top_k), settings.min_retrieval_score)
    if not sources:
        return "I couldn't find relevant information in this document.", []
    context = "\n\n".join(f"[Page {s['page_number']}] {s['text']}" for s in sources)
    broad = is_broad_question(question)
    system = "You are Contextra, a document question-answering assistant. Answer only from the supplied document context. Do not invent facts. If unavailable, say so."
    if broad:
        system += " This is a document-wide request: organize a concise but complete answer across the supplied sections. Do not claim coverage of material absent from the context."
    return complete(system, f"Document context:\n{context}\n\nUser question: {question}", max_tokens=settings.broad_answer_max_tokens if broad else 700), sources
