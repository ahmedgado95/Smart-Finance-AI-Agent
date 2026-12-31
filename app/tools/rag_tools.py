from typing import Dict, Any
from app.services.rag_service import search_documents


def search_finance_docs(query: str, limit: int = 3) -> Dict[str, Any]:
    """
    Search uploaded finance documents (e.g., budget policies, receipts, PDFs)
    for rules, limits, approval requirements, or savings targets.
    Always cite the returned source filename when answering from these results.
    """
    results = search_documents(query=query, limit=limit)
    return {
        "query": query,
        "matches": results,
    }