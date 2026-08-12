from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.database import initialize
from app.api import documents, query, summary
from app.config import get_settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize()
    yield


settings = get_settings()
app = FastAPI(title="Contextra API", version="1.0.0", lifespan=lifespan)
origins = ["http://localhost:5173", settings.frontend_url]
app.add_middleware(CORSMiddleware, allow_origins=list(dict.fromkeys(origins)), allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(summary.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
