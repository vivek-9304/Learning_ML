from functools import lru_cache

from fastapi import FastAPI, File, HTTPException, UploadFile

from .config import get_settings
from .rag import RAGService
from .schemas import IngestResponse, QueryRequest, QueryResponse

app = FastAPI(title="Free RAG API", version="1.0.0")


@lru_cache
def service() -> RAGService:
    return RAGService(get_settings())


@app.get("/health")
def health() -> dict[str, object]:
    rag = service()
    return {"status": "ok", "indexed_chunks": rag.collection.count(), "llm_configured": bool(get_settings().groq_api_key)}


@app.post("/documents", response_model=IngestResponse)
async def ingest_document(file: UploadFile = File(...)) -> IngestResponse:
    try:
        document_id, chunks = service().ingest(file.filename or "upload.txt", await file.read())
        return IngestResponse(document_id=document_id, filename=file.filename or "upload.txt", chunks_indexed=chunks)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    try:
        answer, sources = service().answer(request.question, request.top_k)
        return QueryResponse(answer=answer, sources=sources)
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Generation failed: {error}") from error
