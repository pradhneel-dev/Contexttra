from fastapi import APIRouter, HTTPException
from database.database import get_document
from app.schemas.query import QueryRequest
from app.schemas.response import QueryResponse, Source
from app.services.rag_service import answer_question

router = APIRouter(prefix="/api/documents", tags=["query"])


@router.post("/{document_id}/query", response_model=QueryResponse)
def query_document(document_id: str, body: QueryRequest):
    if not get_document(document_id):
        raise HTTPException(404, "Document not found.")
    answer, sources = answer_question(document_id, body.question.strip())
    return QueryResponse(answer=answer, sources=[Source(**{key: item[key] for key in ("page_number", "chunk_index", "text")}) for item in sources])
