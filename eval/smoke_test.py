import urllib.request
import json

BASE_URL = "http://127.0.0.1:8000"


def get(path: str):
    with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=30) as resp:
        return resp.status, json.loads(resp.read().decode())


def post(path: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.status, json.loads(resp.read().decode())


def run_smoke_tests():
    checks = []

    # 1. Expenses list
    status, body = get("/expenses")
    assert status == 200, f"GET /expenses failed: {status}"
    checks.append(("GET /expenses", status, f"{len(body)} items" if isinstance(body, list) else "ok"))

    # 2. Graph Agent - Expenses route
    status, body = post("/ask/graph", {"question": "كام إجمالي مصاريف الأكل؟", "session_id": "smoke-test"})
    assert status == 200 and body.get("route") == "expenses", f"Expenses route failed: {status} {body}"
    checks.append(("POST /ask/graph (expenses)", status, body.get("answer", "")[:60]))

    # 3. Graph Agent - Policy route (in-scope RAG)
    status, body = post("/ask/graph", {"question": "What is the food budget limit?", "session_id": "smoke-test"})
    assert status == 200 and body.get("route") == "policy", f"Policy route failed: {status} {body}"
    checks.append(("POST /ask/graph (policy)", status, body.get("answer", "")[:60]))

    # 4. Graph Agent - Guardrail (out-of-scope refusal)
    status, body = post("/ask/graph", {"question": "ما هي ضريبة العقارات في اليابان؟", "session_id": "smoke-test"})
    assert status == 200 and body.get("route") == "policy", f"Guardrail route failed: {status} {body}"
    checks.append(("POST /ask/graph (guardrail)", status, body.get("answer", "")[:60]))

    for name, status, detail in checks:
        print(f"[PASS] {name} -> {status} | {detail}")


if __name__ == "__main__":
    run_smoke_tests()