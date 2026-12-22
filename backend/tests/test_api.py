from fastapi.testclient import TestClient

from app.main import app, get_agent


class StubAgent:
    def ask(self, question):
        return {"answer": f"echo: {question}", "intents": ["general"], "trace": [], "latency_ms": 1}


def client():
    app.dependency_overrides[get_agent] = lambda: StubAgent()
    return TestClient(app)


def test_health():
    assert client().get("/health").json() == {"status": "ok"}


def test_ask_returns_answer():
    r = client().post("/ask", json={"question": "Top region?"})
    assert r.status_code == 200
    assert r.json()["answer"] == "echo: Top region?"


def test_ask_validates_input():
    assert client().post("/ask", json={"question": ""}).status_code == 422


def test_rate_limit_per_ip(monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "HOURLY_LIMIT", 2)
    main._hits.clear()
    c = client()
    headers = {"x-forwarded-for": "203.0.113.7"}
    codes = [c.post("/ask", json={"question": "Top region?"}, headers=headers).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    main._hits.clear()