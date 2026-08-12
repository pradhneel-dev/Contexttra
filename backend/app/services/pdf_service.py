from __future__ import annotations

import re
import fitz
from fastapi import HTTPException


def validate_pdf(filename: str | None, content_type: str | None, raw: bytes, max_bytes: int) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file.")
    if content_type and content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(400, "The uploaded file is not a PDF.")
    if not raw:
        raise HTTPException(400, "The PDF is empty.")
    if len(raw) > max_bytes:
        raise HTTPException(413, "The PDF exceeds the upload size limit.")


def extract_pages(raw: bytes) -> list[dict]:
    try:
        pdf = fitz.open(stream=raw, filetype="pdf")
    except Exception as exc:
        raise HTTPException(400, "The PDF could not be opened. It may be malformed.") from exc
    try:
        pages = []
        for number, page in enumerate(pdf, start=1):
            text = re.sub(r"\s+", " ", page.get_text("text")).strip()
            if text:
                pages.append({"page_number": number, "text": text})
        if not pages:
            raise HTTPException(422, "No extractable text was found in this PDF.")
        return pages
    finally:
        pdf.close()
