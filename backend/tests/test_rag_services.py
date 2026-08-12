from types import SimpleNamespace
from unittest.mock import patch

from app.services.rag_service import answer_question
from app.services.summary_service import summarize_document


def test_question_with_low_confidence_context_does_not_call_llm():
    with patch("app.services.rag_service.get_settings", return_value=SimpleNamespace(top_k=5, min_retrieval_score=0.25, broad_retrieval_per_query=6, broad_max_sources=15, broad_answer_max_tokens=1600)), patch(
        "app.services.rag_service.embed_texts", return_value=[[0.1]]
    ), patch(
        "app.services.rag_service.search", return_value=[{"page_number": 1, "chunk_index": 0, "text": "Unrelated text.", "_score": 0.1}]
    ), patch("app.services.rag_service.complete") as complete:
        answer, sources = answer_question("document-id", "Unsupported question")

    assert answer == "I couldn't find relevant information in this document."
    assert sources == []
    complete.assert_not_called()


def test_question_builds_context_from_retrieved_page_aware_chunks():
    source = {"page_number": 5, "chunk_index": 2, "text": "The document's supporting evidence.", "_score": 0.91}
    with patch("app.services.rag_service.get_settings", return_value=SimpleNamespace(top_k=5, min_retrieval_score=0.25, broad_retrieval_per_query=6, broad_max_sources=15, broad_answer_max_tokens=1600)), patch(
        "app.services.rag_service.embed_texts", return_value=[[0.1]]
    ), patch("app.services.rag_service.search", return_value=[source]), patch(
        "app.services.rag_service.complete", return_value="Grounded answer."
    ) as complete:
        answer, sources = answer_question("document-id", "What is the evidence?")

    assert answer == "Grounded answer."
    assert sources == [source]
    assert "[Page 5] The document's supporting evidence." in complete.call_args.args[1]
    assert complete.call_args.kwargs["max_tokens"] == 700


def test_broad_question_uses_multiple_document_filtered_searches_and_diverse_pages():
    page_four = {"document_id": "document-id", "page_number": 4, "chunk_index": 3, "text": "CREATE and SELECT statements.", "_score": 0.91}
    page_twelve = {"document_id": "document-id", "page_number": 12, "chunk_index": 11, "text": "Hospital INSERT and JOIN statements.", "_score": 0.88}
    page_eighteen = {"document_id": "document-id", "page_number": 18, "chunk_index": 17, "text": "Hospital nested query.", "_score": 0.83}
    settings = SimpleNamespace(top_k=5, min_retrieval_score=0.25, broad_retrieval_per_query=6, broad_max_sources=15, broad_answer_max_tokens=1600)
    with patch("app.services.rag_service.get_settings", return_value=settings), patch(
        "app.services.rag_service.embed_texts", return_value=[[0.1], [0.2], [0.3], [0.4]]
    ) as embed, patch("app.services.rag_service.search", side_effect=[[page_four], [page_four, page_twelve], [page_eighteen], []]) as search, patch(
        "app.services.rag_service.complete", return_value="Complete SQL explanation."
    ) as complete:
        answer, sources = answer_question("document-id", "Please explain all the SQL queries")

    assert answer == "Complete SQL explanation."
    assert [source["page_number"] for source in sources] == [4, 12, 18]
    assert embed.call_args.args[0][0] == "Please explain all the SQL queries"
    assert search.call_count == 4
    assert all(call.args[0] == "document-id" for call in search.call_args_list)
    assert complete.call_args.kwargs["max_tokens"] == 1600


def test_broad_question_with_only_low_scores_keeps_unsupported_fallback():
    settings = SimpleNamespace(top_k=5, min_retrieval_score=0.25, broad_retrieval_per_query=6, broad_max_sources=15, broad_answer_max_tokens=1600)
    low_score = {"page_number": 1, "chunk_index": 0, "text": "Unrelated text.", "_score": 0.1}
    with patch("app.services.rag_service.get_settings", return_value=settings), patch(
        "app.services.rag_service.embed_texts", return_value=[[0.1], [0.2], [0.3], [0.4]]
    ), patch("app.services.rag_service.search", return_value=[low_score]), patch("app.services.rag_service.complete") as complete:
        answer, sources = answer_question("document-id", "Explain all the SQL queries")

    assert answer == "I couldn't find relevant information in this document."
    assert sources == []
    complete.assert_not_called()


def test_summary_retrieves_chunks_before_map_reduce_generation():
    chunk = {"page_number": 1, "chunk_index": 0, "text": "The database assignment uses a Book table."}
    with patch("app.services.summary_service.embed_texts", return_value=[[0.1]]), patch(
        "app.services.summary_service.search", return_value=[chunk]
    ) as search, patch("app.services.summary_service.complete", side_effect=["Partial summary.", "Final summary."]) as complete:
        summary = summarize_document("document-id")

    assert summary == "Final summary."
    assert search.call_count == 3
    map_call, reduce_call = complete.call_args_list
    assert "The database assignment uses a Book table." in map_call.args[1]
    assert "Retrieved document excerpt — Page 1, Chunk 0" in map_call.args[1]
    assert "Partial summary." in reduce_call.args[1]
    assert "The database assignment uses a Book table." in reduce_call.args[1]


def test_summary_empty_retrieval_returns_safe_message_without_calling_groq():
    with patch("app.services.summary_service.embed_texts", return_value=[[0.1]]), patch(
        "app.services.summary_service.search", return_value=[]
    ), patch("app.services.summary_service.complete") as complete:
        summary = summarize_document("document-id")

    assert summary == "No document content is available for summarization."
    complete.assert_not_called()
