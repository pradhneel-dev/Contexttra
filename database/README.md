# Contextra metadata database

`contextra.db` is created automatically when the FastAPI application starts. It holds only document metadata. Embeddings and chunk text are stored in Qdrant, never SQLite.

`schema.sql` is the initial schema; future schema changes belong in `migrations/`.
