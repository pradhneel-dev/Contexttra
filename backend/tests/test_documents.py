import pytest
from fastapi import HTTPException
from app.services.pdf_service import validate_pdf


def test_rejects_non_pdf():
    with pytest.raises(HTTPException) as error:
        validate_pdf("notes.txt", "text/plain", b"hello", 100)
    assert error.value.status_code == 400


def test_rejects_empty_pdf():
    with pytest.raises(HTTPException) as error:
        validate_pdf("blank.pdf", "application/pdf", b"", 100)
    assert error.value.status_code == 400
