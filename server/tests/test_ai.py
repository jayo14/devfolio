import sys
from pathlib import Path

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

    monkeypatch.setattr(ai, "select_model", lambda *_: ("llama-3.3-70b-versatile", 7))
    saved = client.put("/api/ai/providers/groq", json={"apiKey": "secret-key-1234"}, headers=headers)
    assert saved.json()["keyHint"] == "…1234"
    assert "secret-key" not in saved.text
    assert "llama.com" in saved.json()["modelIconUrl"]

    listed = client.get("/api/ai/providers", headers=headers)
    assert [p["id"] for p in listed.json()] == ["groq", "openrouter", "nvidia"]
    assert "secret-key" not in listed.text

    assert client.delete("/api/ai/providers/groq", headers=headers).status_code == 204
    assert not client.get("/api/ai/providers", headers=headers).json()[0]["configured"]
