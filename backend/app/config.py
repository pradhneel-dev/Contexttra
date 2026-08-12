from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    groq_api_key: str | None = None
    qdrant_url: str | None = None
    qdrant_api_key: str | None = None
    qdrant_collection_name: str = "contextra_documents"
    frontend_url: str = "http://localhost:5173"
    max_upload_mb: int = 15
    chunk_size_words: int = 650
    chunk_overlap_words: int = 100
    top_k: int = 5
    min_retrieval_score: float = 0.25
    broad_retrieval_per_query: int = 6
    broad_max_sources: int = 15
    broad_answer_max_tokens: int = 1600


@lru_cache
def get_settings() -> Settings:
    return Settings()
