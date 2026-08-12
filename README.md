# Contextra

Contextra is a minimal, full-stack RAG application for PDF summarization and document-grounded Q&A. It extracts PDF text page by page, chunks and embeds it locally, stores vectors in Qdrant Cloud, and uses Groq to produce concise answers with source snippets.

## Features

- PDF ingestion with size/type validation
- PyMuPDF page-aware text extraction
- Configurable overlapping chunks and local MiniLM embeddings
- Qdrant semantic retrieval filtered to the selected document
- Groq-backed RAG answers and map/reduce-style summaries
- Source attribution with page numbers and snippets
- SQLite document metadata (no embeddings or credentials)

## Architecture

```mermaid
flowchart TD
  UI[React / Vite frontend] --> API[FastAPI backend]
  API --> PDF[PyMuPDF extraction and chunking]
  PDF --> EMB[MiniLM embeddings]
  EMB --> Q[Qdrant Cloud]
  API --> DB[(SQLite metadata)]
  Q --> R[Document-filtered retrieval]
  R --> G[Groq LLM]
  G --> UI
```

## RAG pipeline

PDF → text extraction → page-aware chunking → embeddings → Qdrant → semantic retrieval → focused context → Groq LLM → answer + sources.

## Folder responsibilities

- `frontend/`: React/Vite/Tailwind user interface and API client.
- `backend/`: FastAPI routes, PDF pipeline, embeddings, Qdrant, Groq, and tests.
- `database/`: SQLite schema and the focused metadata repository. The generated `contextra.db` remains local and ignored by Git.

## Local setup

1. Configure and start the backend:

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # Set GROQ_API_KEY, QDRANT_URL, and QDRANT_API_KEY in .env
   PYTHONPATH=.. uvicorn app.main:app --reload
   ```

2. In another terminal, configure and start the frontend:

   ```bash
   cd frontend
   cp .env.example .env
   npm install
   npm run dev
   ```

`VITE_API_URL` defaults to `http://localhost:8000`; set it to a deployed backend URL for production. `FRONTEND_URL` configures the backend CORS origin.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Returns `{ "status": "ok" }` |
| POST | `/api/documents/upload` | Upload PDF as multipart field `file` |
| POST | `/api/documents/{id}/summary` | Generate a concise document summary |
| POST | `/api/documents/{id}/query` | Send `{ "question": "..." }`, receive answer and sources |

## Deployment

Deploy `frontend/` as a static Vite site and `backend/` as an ASGI service independently. Set `VITE_API_URL` on the frontend host. Set `GROQ_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME`, and `FRONTEND_URL` only on the backend host. Create a Qdrant Cloud cluster first; the collection is initialized automatically on first ingestion.

## Limitations

This MVP only extracts embedded text, so scanned PDFs require OCR before upload. Summaries use representative retrieval and are intentionally brief; large document processing is synchronous. There is no authentication or persistent PDF file storage.
