import json
import os
import sys
import urllib.error
import urllib.request


API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


def request(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = None
    headers = {"Content-Type": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{API_BASE_URL}{path}", data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    try:
        health = request("/api/health")
        print("HEALTH:", json.dumps(health, ensure_ascii=False, indent=2))

        chat = request(
            "/api/chat/message",
            method="POST",
            payload={"message": "Как получить консультацию по ФГИС Семеноводство? Нужен ли оператор?"},
        )
        print("CHAT:", json.dumps(chat, ensure_ascii=False, indent=2))

        finalized = request("/api/chat/finalize", method="POST", payload={"session_id": chat["session_id"]})
        print("FINALIZE:", json.dumps(finalized, ensure_ascii=False, indent=2))

        requests = request("/api/admin/requests")
        print(f"ADMIN_REQUESTS: {len(requests)}")

        documents = request("/api/knowledge/documents")
        print(f"KNOWLEDGE_DOCUMENTS: {len(documents)}")
        return 0
    except urllib.error.HTTPError as exc:
        print(f"HTTP error: {exc.code} {exc.read().decode('utf-8', errors='replace')}", file=sys.stderr)
    except Exception as exc:
        print(f"Smoke test failed: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

