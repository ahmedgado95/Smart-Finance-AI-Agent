from fastapi import APIRouter
from pydantic import BaseModel
from app.services.rag_service import ingest_documents, search_documents

router = APIRouter(prefix="/rag", tags=["RAG"])


class RagSearchRequest(BaseModel):
    query: str
    limit: int = 3


@router.post("/ingest")
def ingest():
    return ingest_documents()


@router.post("/search")
def search(payload: RagSearchRequest):
    results = search_documents(query=payload.query, limit=payload.limit)
    return {"query": payload.query, "results": results}