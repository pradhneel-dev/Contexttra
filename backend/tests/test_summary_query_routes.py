from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


DOCUMENT_ID = "6c9270c2-84d3-44c6-b2f2-5ac5a358ff85"
DOCUMENT = {"id": DOCUMENT_ID, "filename": "example.pdf", "page_count": 2, "chunk_count": 2, "status": "processed"}


def test_summary_route_returns_service_summary():
    with TestClient(app) as client, patch("app.api.summary.get_document", return_value=DOCUMENT), patch(
        "app.api.summary.summarize_document", return_value="A document-grounded summary."
    ) as summarize:
        response = client.post(f"/api/documents/{DOCUMENT_ID}/summary")

    assert response.status_code == 200
    assert response.json() == {"summary": "A document-grounded summary."}
    summarize.assert_called_once_with(DOCUMENT_ID)


def test_query_route_returns_answer_and_page_aware_sources():
    sources = [{"page_number": 2, "chunk_index": 3, "text": "Evidence from page two.", "_score": 0.9}]
    with TestClient(app) as client, patch("app.api.query.get_document", return_value=DOCUMENT), patch(
        "app.api.query.answer_question", return_value=("Grounded answer.", sources)
    ) as answer_question:
        response = client.post(f"/api/documents/{DOCUMENT_ID}/query", json={"question": "What does it say?"})

    assert response.status_code == 200
    assert response.json() == {"answer": "Grounded answer.", "sources": [{"page_number": 2, "chunk_index": 3, "text": "Evidence from page two."}]}
    answer_question.assert_called_once_with(DOCUMENT_ID, "What does it say?")


def test_query_route_rejects_invalid_question_before_retrieval():
    with TestClient(app) as client:
        response = client.post(f"/api/documents/{DOCUMENT_ID}/query", json={"question": " "})

    assert response.status_code == 422
