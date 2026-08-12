"""Small SQLite repository for document metadata only."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "contextra.db"
SCHEMA_PATH = ROOT / "schema.sql"


def connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize() -> None:
    with connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text())


def create_document(document_id: str, filename: str, page_count: int, chunk_count: int, status: str) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        conn.execute(
            "INSERT INTO documents (id, filename, page_count, chunk_count, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (document_id, filename, page_count, chunk_count, status, created_at),
        )
    return get_document(document_id)  # type: ignore[return-value]


def get_document(document_id: str) -> dict | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
    return dict(row) if row else None
