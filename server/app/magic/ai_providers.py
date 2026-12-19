"""AI providers configured from the admin dashboard: model discovery, selection and calls."""

import base64
import hashlib
import json
import logging
import re
import time

import httpx
from cryptography.fernet import Fernet, InvalidToken

from app.auth import SECRET_KEY

logger = logging.getLogger("magic_ai")

PROVIDERS = {
    "groq": {"name": "Groq", "base": "https://api.groq.com/openai/v1", "domain": "groq.com"},
    "openrouter": {"name": "OpenRouter", "base": "https://openrouter.ai/api/v1", "domain": "openrouter.ai"},
    "nvidia": {"name": "NVIDIA NIM", "base": "https://integrate.api.nvidia.com/v1", "domain": "nvidia.com"},
}

# Model-id fragment -> website whose favicon represents the model. First match wins.
MODEL_VENDORS = (
    ("claude", "anthropic.com"), ("gpt", "openai.com"), ("openai", "openai.com"),
    ("gemini", "gemini.google.com"), ("gemma", "google.com"), ("llama", "llama.com"),
    ("qwen", "qwen.ai"), ("deepseek", "deepseek.com"), ("mistral", "mistral.ai"),
    ("kimi", "moonshot.ai"), ("moonshot", "moonshot.ai"), ("glm", "z.ai"),
    ("minimax", "minimax.io"), ("nemotron", "nvidia.com"), ("grok", "x.ai"),
    ("cohere", "cohere.com"), ("command", "cohere.com"), ("phi-", "microsoft.com"),
    ("nvidia", "nvidia.com"), ("meta", "meta.com"),
)

# Not general-purpose chat models.
UNSUITABLE = re.compile(
    r"embed|guard|safety|rerank|whisper|tts|audio|speech|orpheus|lyria|image|banana|clip|"
    r"translat|-mt\d|detector|decision|decider|extract|summari[sz]e|toolcall|coder|starcoder|"
    r"pii|calibration|riva|retriever|cosmos|compound"
)

# Writing-quality tiers by model family; the live test call has the final word.
FAMILY_SCORES = (
    (r"claude-(fable|opus|mythos)", 100), (r"gpt-[56](?!.*oss)", 95), (r"gemini.*pro", 92),
    (r"claude-sonnet", 90), (r"kimi", 82), (r"glm", 80), (r"deepseek", 79), (r"qwen", 77),
    (r"gpt-oss-120b", 76), (r"nemotron.*ultra", 74), (r"minimax", 72), (r"mistral-large", 72),
    (r"llama-(4|3\.3)", 70), (r"nemotron.*super", 68), (r"claude|gemini", 66),
    (r"gpt-oss", 60), (r"gemma", 55), (r"llama|mistral", 50),
)

MAX_TEST_CALLS = 6
FALLBACKS_PER_PROVIDER = 4
GENERATION_BUDGET_SECONDS = 240


class ProviderError(Exception):
    """A message safe to show to the admin."""


def favicon(domain: str) -> str:
    return f"https://www.google.com/s2/favicons?domain={domain}&sz=64"


def model_icon(model: str) -> str:
    lower = model.lower()
    domain = next((d for key, d in MODEL_VENDORS if key in lower), None)
    return favicon(domain) if domain else ""


def _cipher() -> Fernet:
    digest = hashlib.sha256(f"ai-keys:{SECRET_KEY}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_key(key: str) -> str:
    return _cipher().encrypt(key.encode()).decode()


def decrypt_key(token: str) -> str:
    """Empty when the server secret changed and the stored key can no longer be read."""
    try:
        return _cipher().decrypt(token.encode()).decode()
    except InvalidToken:
        return ""


def score_model(model: str) -> float:
    name = model.lower()
    score = next((s for pattern, s in FAMILY_SCORES if re.search(pattern, name)), 30)
    # Newer versions and larger weights break ties inside a family.
    version = re.search(r"(?<![\d.])(\d(?:\.\d+)?)(?![\d.]*b)", name)
    size = re.search(r"(\d+)b(?![a-z])", name)
    score += min(float(version.group(1)), 9.9) / 10 if version else 0
    score += min(int(size.group(1)), 999) / 1000 if size else 0
    if re.search(r"mini(?!max)|nano|lite|flash|small|instant|lightning|haiku|luna", name):
        score -= 9
    return score


def rank_models(provider: str, ids: list, allow_paid: bool = False) -> list:
    """Usable chat models, best first. OpenRouter stays on free models unless allowed."""
    usable = [
        m for m in ids
        if not m.startswith("~")
        and not m.endswith((":batch", ":tee"))
        and not UNSUITABLE.search(m.lower())
        and (provider != "openrouter" or allow_paid or m.endswith(":free"))
    ]
    return sorted(usable, key=score_model, reverse=True)


def chat(provider: str, key: str, model: str, prompt: str, timeout: float = 40.0) -> str:
    res = httpx.post(
        f"{PROVIDERS[provider]['base']}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
        timeout=timeout,
    )
    res.raise_for_status()
    content = res.json()["choices"][0]["message"].get("content") or ""
    return re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()


def list_models(provider: str, key: str) -> list:
    try:
        res = httpx.get(
            f"{PROVIDERS[provider]['base']}/models",
            headers={"Authorization": f"Bearer {key}"},
            timeout=40.0,
        )
        res.raise_for_status()
        return [m["id"] for m in res.json()["data"] if m.get("active", True)]
    except httpx.HTTPStatusError as e:
        if e.response.status_code in (401, 403):
            raise ProviderError("The API key was rejected")
        raise ProviderError(f"Model list failed with HTTP {e.response.status_code}")
    except (httpx.HTTPError, KeyError, ValueError):
        raise ProviderError("Could not fetch the model list; try again")


def _family(model: str) -> str:
    return next((pattern for pattern, _ in FAMILY_SCORES if re.search(pattern, model.lower())), model)


def pick_fallbacks(ranked: list, primary: str) -> list:
    """Next-best models, other families first so one outage does not take them all."""
    rest = [m for m in ranked if m != primary]
    seen, diverse = {_family(primary)}, []
    for model in rest:
        if _family(model) not in seen:
            seen.add(_family(model))
            diverse.append(model)
    return (diverse + [m for m in rest if m not in diverse])[:FALLBACKS_PER_PROVIDER]


def select_model(provider: str, key: str, allow_paid: bool = False) -> tuple[str, list, int]:
    """Return (best model that answers with this key, fallbacks, number of usable models).

    OpenRouter and NVIDIA list models without checking the key, so the test call
    is also what proves the key works.
    """
    ranked = rank_models(provider, list_models(provider, key), allow_paid)
    if not ranked:
        raise ProviderError("No suitable chat model is available")
    failed = []
    for model in ranked[:MAX_TEST_CALLS]:
        try:
            if chat(provider, key, model, 'Reply with only this JSON: {"ok": true}', timeout=20.0):
                usable = [m for m in ranked if m not in failed]
                return model, pick_fallbacks(usable, model), len(ranked)
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (401, 403):
                raise ProviderError("The API key was rejected")
            logger.warning("%s %s unavailable: HTTP %s", provider, model, e.response.status_code)
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            logger.warning("%s %s unavailable: %s", provider, model, type(e).__name__)
        failed.append(model)
    raise ProviderError("None of the top models answered; check the key's access and quota")


def generate(saved: list, prompt: str, parse):
    """First parseable answer across every provider and its models, or None.

    ``saved`` holds (provider, key, model, fallbacks_json, allow_paid), best provider first.
    """
    deadline = time.monotonic() + GENERATION_BUDGET_SECONDS
    for provider, key, primary, fallbacks_json, allow_paid in saved:
        fallbacks = json.loads(fallbacks_json or "[]")
        if not fallbacks:  # saved before fallbacks were stored
            try:
                ranked = rank_models(provider, list_models(provider, key), allow_paid)
                fallbacks = pick_fallbacks(ranked, primary)
            except ProviderError as e:
                logger.warning("%s fallbacks unavailable: %s", provider, e)

        for model in [primary, *fallbacks]:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            try:
                data = parse(chat(provider, key, model, prompt, timeout=min(remaining, 60.0)))
                if data:
                    return data
                logger.warning("%s %s returned no usable JSON", provider, model)
            except httpx.HTTPStatusError as e:
                logger.warning("%s %s failed: HTTP %s", provider, model, e.response.status_code)
                if e.response.status_code == 401:
                    break  # the key is bad, so every model of this provider will be
            except Exception as e:
                logger.warning("%s %s failed: %s", provider, model, type(e).__name__)
    return None
