from typing import Dict, Any
from app.services.rag_service import search_documents

MIN_VECTOR_SCORE = 0.50


def search_finance_docs(query: str, limit: int = 3) -> dict:
    """
    Search personal finance policy documents (budget_policy.md, etc.).
    Returns a grounded refusal flag if no relevant passage is found.
    """
    results = search_documents(query=query, limit=limit, hybrid=True)

    if not results or max(r.get("vector_score", 0.0) for r in results) < MIN_VECTOR_SCORE:
        return {
            "found": False,
            "message": "No relevant information found in the finance policy documents. Do not fabricate an answer.",
            "results": [],
        }

    return {
        "found": True,
        "results": results,
    }