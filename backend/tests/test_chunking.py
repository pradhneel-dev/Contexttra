from uuid import UUID
from app.services.chunking_service import chunk_pages
from app.services.vector_service import chunk_point_id


def test_chunking_preserves_page_and_overlap():
    chunks = chunk_pages([{"page_number": 4, "text": "one two three four five six"}], chunk_size=3, overlap=1)
    assert [chunk["text"] for chunk in chunks] == ["one two three", "three four five", "five six"]
    assert all(chunk["page_number"] == 4 for chunk in chunks)


def test_chunk_point_id_is_valid_and_deterministic_uuid():
    document_id = "1ef6a8e2-93fd-4c90-83f4-bb36d5df1a0a"
    point_id = chunk_point_id(document_id, 12)

    assert str(UUID(point_id)) == point_id
    assert point_id == chunk_point_id(document_id, 12)
    assert point_id != chunk_point_id(document_id, 13)
