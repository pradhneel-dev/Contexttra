from fastapi import APIRouter, HTTPException
from database.database import get_document
from app.schemas.response import SummaryResponse
from app.services.summary_service import summarize_document

router = APIRouter(prefix="/api/documents", tags=["summary"])


@router.post("/{document_id}/summary", response_model=SummaryResponse)
def document_summary(document_id: str):
    if not get_document(document_id):
        raise HTTPException(404, "Document not found.")
    return SummaryResponse(summary=summarize_document(document_id))
