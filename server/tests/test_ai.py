import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.magic import ai_providers as ai
from test_api import client, get_auth_headers


def test_ranking_prefers_strong_chat_models():
    ids = ["nvidia/nv-embed-v1", "google/gemma-3-4b-it", "moonshotai/kimi-k3.1-pro", "z-ai/glm-5.3-flash"]
    assert ai.rank_models("nvidia", ids)[0] == "moonshotai/kimi-k3.1-pro"
    assert "nvidia/nv-embed-v1" not in ai.rank_models("nvidia", ids)

    openrouter = ["anthropic/claude-opus-5.5", "z-ai/glm-5.3:free"]
    assert ai.rank_models("openrouter", openrouter) == ["z-ai/glm-5.3:free"]
    assert ai.rank_models("openrouter", openrouter, allow_paid=True)[0] == "anthropic/claude-opus-5.5"


def test_provider_keys_are_saved_only_when_valid_and_never_returned(monkeypatch):
    headers = get_auth_headers()
    assert client.get("/api/ai/providers").status_code == 401

    def reject(*_):
        raise ai.ProviderError("The API key was rejected")

    monkeypatch.setattr(ai, "select_model", reject)
    res = client.put("/api/ai/providers/groq", json={"apiKey": "bad-key"}, headers=headers)
    assert res.status_code == 422

    monkeypatch.setattr(ai, "select_model", lambda *_: ("llama-3.3-70b-versatile", ["qwen/qwen3-32b"], 7))
    saved = client.put("/api/ai/providers/groq", json={"apiKey": "secret-key-1234"}, headers=headers)
    assert saved.json()["keyHint"] == "…1234"
    assert "secret-key" not in saved.text
    assert "llama.com" in saved.json()["modelIconUrl"]

    assert saved.json()["fallbacks"][0]["model"] == "qwen/qwen3-32b"

    listed = client.get("/api/ai/providers", headers=headers)
    assert [p["id"] for p in listed.json()] == ["groq", "openrouter", "nvidia"]
    assert "secret-key" not in listed.text

    assert client.delete("/api/ai/providers/groq", headers=headers).status_code == 204
    assert not client.get("/api/ai/providers", headers=headers).json()[0]["configured"]


def test_generation_falls_back_across_models_and_providers(monkeypatch):
    calls = []

    def fake_chat(provider, key, model, prompt, timeout):
        calls.append(model)
        if provider == "groq":
            request = httpx.Request("POST", "https://example.com")
            raise httpx.HTTPStatusError("busy", request=request, response=httpx.Response(429, request=request))
        return "not json" if model == "n1" else "ok"

    monkeypatch.setattr(ai, "chat", fake_chat)
    saved = [("groq", "k", "g1", '["g2"]', False), ("nvidia", "k", "n1", '["n2"]', False)]
    assert ai.generate(saved, "p", lambda text: {"a": 1} if text == "ok" else None) == {"a": 1}
    assert calls == ["g1", "g2", "n1", "n2"]


def test_fallbacks_prefer_other_families():
    ranked = ["kimi-k3", "kimi-k2", "glm-5", "qwen-4"]
    assert ai.pick_fallbacks(ranked, "kimi-k3") == ["glm-5", "qwen-4", "kimi-k2"]


def test_auto_migration_adds_fallback_column(tmp_path):
    from sqlalchemy import create_engine, inspect, text

    from app.database import run_auto_migrations

    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE ai_providers (id TEXT PRIMARY KEY)"))
    run_auto_migrations(engine)
    assert "fallback_models" in {c["name"] for c in inspect(engine).get_columns("ai_providers")}
