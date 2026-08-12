from unittest.mock import Mock, patch

from app.services.vector_service import ensure_collection, search


def test_collection_initialization_indexes_document_id():
    client = Mock()
    client.collection_exists.return_value = True

    with patch("app.services.vector_service._client", return_value=client):
        ensure_collection(384)

    client.create_collection.assert_not_called()
    client.create_payload_index.assert_called_once()
    assert client.create_payload_index.call_args.kwargs["field_name"] == "document_id"


def test_search_always_filters_to_requested_document():
    client = Mock()
    client.query_points.return_value.points = []
    with patch("app.services.vector_service.ensure_collection"), patch("app.services.vector_service._client", return_value=client):
        search("document-a", [0.1, 0.2], 5)

    query_filter = client.query_points.call_args.kwargs["query_filter"]
    assert query_filter.must[0].match.value == "document-a"
