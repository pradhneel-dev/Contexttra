from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from database.database import create_document
from app.config import get_settings
from app.schemas.document import DocumentResponse
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import embed_texts
from app.services.pdf_service import extract_pages, validate_pdf
from app.services.vector_service import upsert_chunks


router = APIRouter(prefix="/api/documents", tags=["documents"])

EMBEDDING_BATCH_SIZE = 8


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(file: UploadFile = File(...)):
    settings = get_settings()

    raw = await file.read()

    validate_pdf(
        file.filename,
        file.content_type,
        raw,
        settings.max_upload_mb * 1024 * 1024,
    )

    filename = Path(file.filename or "document.pdf").name

    pages = extract_pages(raw)
    chunks = chunk_pages(
        pages,
        settings.chunk_size_words,
        settings.chunk_overlap_words,
    )

    if not chunks:
        raise HTTPException(
            422,
            "No text chunks could be created from this PDF.",
        )

    document_id = str(uuid4())

    try:
        for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
            chunk_batch = chunks[start : start + EMBEDDING_BATCH_SIZE]

            texts = [chunk["text"] for chunk in chunk_batch]
            vectors = embed_texts(texts)

            upsert_chunks(
                chunk_batch,
                vectors,
                document_id,
                filename,
            )

            del vectors
            del texts
            del chunk_batch

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            503,
            "Document processing failed. Check embedding and vector database configuration.",
        ) from exc

    document = create_document(
        document_id,
        filename,
        len(pages),
        len(chunks),
        "processed",
    )

    return DocumentResponse(
        document_id=document["id"],
        filename=document["filename"],
        page_count=document["page_count"],
        chunk_count=document["chunk_count"],
        status=document["status"],
    )