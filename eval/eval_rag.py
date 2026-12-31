import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.rag_service import search_documents


def evaluate_mode(dataset: List[Dict[str, Any]], hybrid: bool, k: int = 3) -> Dict[str, Any]:
    answerable_cases = [item for item in dataset if item.get("answerable", True)]
    hits = 0
    keyword_hits = 0
    reciprocal_ranks = []

    for case in answerable_cases:
        query = case["query"]
        expected_source = case.get("expected_source")
        expected_keyword = (case.get("expected_keyword") or "").lower()

        results = search_documents(query=query, limit=k, hybrid=hybrid)

        found_rank = None
        for idx, res in enumerate(results, start=1):
            if res.get("source") == expected_source:
                found_rank = idx
                break

        if found_rank is not None:
            hits += 1
            reciprocal_ranks.append(1.0 / found_rank)
        else:
            reciprocal_ranks.append(0.0)

        combined_text = " ".join((r.get("text") or "").lower() for r in results)
        if expected_keyword and expected_keyword in combined_text:
            keyword_hits += 1

    total = max(len(answerable_cases), 1)
    return {
        "mode": "hybrid_rrf" if hybrid else "vector_only",
        "k": k,
        "cases": len(answerable_cases),
        "hit_rate_at_k": round(hits / total, 4),
        "mrr_at_k": round(sum(reciprocal_ranks) / total, 4),
        "keyword_recall_at_k": round(keyword_hits / total, 4),
    }


def main() -> None:
    eval_path = Path(__file__).with_name("rag_eval_set.json")
    dataset = json.loads(eval_path.read_text(encoding="utf-8"))

    vector_report = evaluate_mode(dataset, hybrid=False, k=3)
    hybrid_report = evaluate_mode(dataset, hybrid=True, k=3)

    print(json.dumps({"vector_only": vector_report, "hybrid_rrf": hybrid_report}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
