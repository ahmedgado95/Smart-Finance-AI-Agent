import os
import uuid
from typing import List, Dict, Any
from pathlib import Path
from pypdf import PdfReader
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from google import genai
from dotenv import load_dotenv

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "finance_docs")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
DOCS_DIR = Path("docs")

qdrant = QdrantClient(url=QDRANT_URL)
genai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
    """Splits text into overlapping character chunks."""
    chunks = []
    start = 0
    text = text.strip()
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def _get_embedding(text: str) -> List[float]:
    """Generates an embedding vector using Gemini."""
    response = genai_client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
    )
    return response.embeddings[0].values


def _ensure_collection(vector_size: int) -> None:
    """Creates the Qdrant collection if it does not exist."""
    collections = [c.name for c in qdrant.get_collections().collections]
    if COLLECTION_NAME not in collections:
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def _extract_documents(docs_dir: Path = DOCS_DIR) -> List[Dict[str, Any]]:
    """Reads .md, .txt, and .pdf files from docs/ into chunk dicts with metadata."""
    records: List[Dict[str, Any]] = []
    if not docs_dir.exists():
        return records

    for file_path in docs_dir.iterdir():
        if not file_path.is_file():
            continue

        suffix = file_path.suffix.lower()
        if suffix in {".md", ".txt"}:
            content = file_path.read_text(encoding="utf-8")
            for idx, chunk in enumerate(_chunk_text(content)):
                records.append({
                    "text": chunk,
                    "source": file_path.name,
                    "page": 1,
                    "chunk_index": idx,
                })
        elif suffix == ".pdf":
            reader = PdfReader(str(file_path))
            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                for idx, chunk in enumerate(_chunk_text(page_text)):
                    records.append({
                        "text": chunk,
                        "source": file_path.name,
                        "page": page_num,
                        "chunk_index": idx,
                    })
    return records


def ingest_documents() -> Dict[str, Any]:
    """Ingests all documents in docs/ into Qdrant."""
    records = _extract_documents()
    if not records:
        return {"status": "empty", "chunks_ingested": 0, "files": []}

    first_vector = _get_embedding(records[0]["text"])
    _ensure_collection(len(first_vector))

    points: List[PointStruct] = []
    for i, rec in enumerate(records):
        vector = first_vector if i == 0 else _get_embedding(rec["text"])
        points.append(
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=rec,
            )
        )

    qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    unique_files = sorted({r["source"] for r in records})

    return {
        "status": "success",
        "collection": COLLECTION_NAME,
        "chunks_ingested": len(points),
        "files": unique_files,
    }


def search_documents(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """Searches Qdrant for the most relevant document chunks."""
    query_vector = _get_embedding(query)
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=limit,
    ).points

    return [
        {
            "score": round(hit.score, 4),
            "source": hit.payload.get("source"),
            "page": hit.payload.get("page"),
            "text": hit.payload.get("text"),
        }
        for hit in results
    ]