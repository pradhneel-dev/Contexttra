from pydantic import BaseModel


class Source(BaseModel):
    page_number: int
    chunk_index: int
    text: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[Source]


class SummaryResponse(BaseModel):
    summary: str
