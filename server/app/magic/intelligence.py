import asyncio
from datetime import datetime
import json
import logging
import os
import re
import httpx

logger = logging.getLogger("magic_intelligence")


# ──────────────────────────────────────────────────────────────────────────────
# Field/category keyword maps (used by the deterministic fallback)
# ──────────────────────────────────────────────────────────────────────────────
_FIELD_KEYWORDS = {
    "Artificial Intelligence": [
        "ai", "artificial intelligence", "machine learning", "llm", "gpt",
        "agent", "automation", "computer vision", "nlp", "neural", "model",
        "generative", "ml ", "deep learning",
    ],
    "Web3 / Blockchain": [
        "web3", "blockchain", "crypto", "ethereum", "solana", "smart contract",
        "defi", "nft", "token", "wallet", "solidity",
    ],
    "FinTech": [
        "fintech", "finance", "banking", "payment", "pay", "transaction",
        "invoice", "billing", "wallet", "ledger", "trading",
    ],
    "E-Commerce": [
        "e-commerce", "ecommerce", "shop", "store", "cart", "checkout",
        "marketplace", "retail", "d2c", "conversion",
    ],
    "HealthTech": [
        "health", "medical", "clinic", "patient", "telehealth", "hipaa",
        "wellness", "fitness", "pharma",
    ],
    "EdTech": [
        "edtech", "education", "learning", "course", "student", "classroom",
        "tutor", "academy", "school", "assignment",
    ],
    "Product Design & Development": [
        "design", "studio", "portfolio", "creative", "agency", "ux", "ui",
    ],
    "Developer Infrastructure": [
        "devops", "infrastructure", "ci/cd", "deployment", "api", "sdk",
        "platform", "tooling", "cli", "automation",
    ],
}

def _mentions(text: str, keyword: str) -> bool:
    """Whole-word match (plurals allowed), so "ai" does not match "maintain"."""
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(keyword.strip())}s?(?![a-z0-9])", text))


def _clean_name(name: str) -> str:
    if not name:
        return "Featured Project"
    clean = re.sub(r"\s+[\|\-\–\—]\s+.*$", "", name).strip()
    clean = re.sub(r"[-_]+", " ", clean).title()
    return clean or "Featured Project"


_SECTION_HEADINGS = {
    "problem": ("problem", "why", "motivation", "pain point", "background"),
    "targetAudience": ("who is it for", "who it's for", "who is this for", "audience", "target users", "users"),
    "solution": ("solution", "how it works", "features", "key features", "what it does"),
    "whyNow": ("why now",),
}


def _strip_markdown(line: str) -> str:
    line = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", "", line)
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
    return re.sub(r"[*_`>]+", "", line).strip()


def _readme_sections(readme: str) -> dict:
    """Return the author's own words for each pillar that has a README section."""
    sections, heading, in_code = {}, "", False
    for raw in readme.splitlines():
        if raw.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = re.match(r"#{1,4}\s+(.*)", raw)
        if match:
            heading = re.sub(r"[^a-z' ]", "", match.group(1).lower()).strip()
            heading = heading.removeprefix("the ")
            continue
        line = _strip_markdown(raw)
        if not line or line.startswith(("|", "---")):
            continue
        for key, names in _SECTION_HEADINGS.items():
            if heading in names:
                sections.setdefault(key, []).append(re.sub(r"^(?:[-+]|\d+\.)\s+", "", line).rstrip(".") + ".")
    return {k: " ".join(v)[:600].strip() for k, v in sections.items()}


def _infer_field_and_category(text_corpus: str, technologies: list) -> tuple:
    """Infer (field, category) from project text + technology stack."""
    best_field = "Full-Stack Development"
    best_category = "Web Application"
    best_score = 0

    for field, keywords in _FIELD_KEYWORDS.items():
        score = sum(1 for kw in keywords if _mentions(text_corpus, kw))
        if score > best_score:
            best_score = score
            best_field = field
            best_category = f"{field} Application"

    # Tech-based overrides when text signals are weak
    tech_str = " ".join(technologies).lower()
    if best_score == 0:
        if any(k in tech_str for k in ("react", "next.js", "vue", "svelte", "astro")):
            best_field = "Frontend & UI Architecture"
            best_category = "Web Application"
        elif any(k in tech_str for k in ("fastapi", "django", "express", "flask")):
            best_field = "Backend Engineering & API Design"
            best_category = "Backend Service"
        elif any(k in tech_str for k in ("docker", "kubernetes", "aws", "terraform")):
            best_field = "DevOps & Cloud Infrastructure"
            best_category = "Infrastructure Platform"

    return best_field, best_category


def synthesize_project_intelligence(website_data: dict, repo_data: dict) -> dict:
    """Combines verified website facts and repository analysis into structured
    project intelligence.  Without an LLM it only reuses the
    project's own text and leaves unknown fields empty.
    """
    # 1. Clean project name
    name = _clean_name(
        repo_data.get("name")
        or website_data.get("title")
        or "Featured Project"
    )

    # Keep the site's own casing ("SpeakPay") when it matches the repository name.
    brand = re.split(r"\s+[|\-–—:]\s+", website_data.get("title") or "")[0].strip()
    squash = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    if brand and squash(brand) == squash(name):
        name = brand

    # 2. Gather all available text signals
    repo_desc = (repo_data.get("description") or "").strip()
    web_desc = (website_data.get("description") or "").strip()
    headings = website_data.get("headings") or []
    navigation = website_data.get("navigation") or []
    text_preview = (website_data.get("textPreview") or "").strip()
    readme_snippet = (repo_data.get("readmeSnippet") or "").strip()

    heading_text = " ".join(headings)
    nav_text = " ".join(navigation)

    # 3. Description — prefer real copy, fall back to an honest summary
    description = ""
    if repo_desc and len(repo_desc) > 15:
        description = repo_desc
    elif web_desc and len(web_desc) > 15:
        description = web_desc
    elif readme_snippet:
        lines = [ln.strip("#* \t") for ln in readme_snippet.split("\n") if ln.strip()]
        for line in lines[1:6]:
            if len(line) > 25:
                description = line
                break

    if not description:
        description = web_desc or heading_text[:200]
    if len(description) > 900:
        description = description[:897].rsplit(" ", 1)[0] + "..."

    summary = (web_desc or repo_desc or description)[:220]
    if len(summary) > 217:
        summary = summary[:217].rsplit(" ", 1)[0] + "..."

    # 4. Technologies — merge GitHub + live-website detections
    repo_techs = repo_data.get("technologies", []) or []
    repo_languages = repo_data.get("languages", []) or []
    website_techs = website_data.get("websiteTechnologies", []) or []
    all_techs = sorted(list(set(repo_techs + repo_languages + website_techs)))

    # 4. Field & category from actual content, not templates
    text_corpus = " ".join(
        [name, description, heading_text, nav_text, text_preview,
         " ".join(all_techs)]
    ).lower()
    field, category = _infer_field_and_category(text_corpus, all_techs)

    # 5. Client
    client = name
    if repo_data.get("fullName"):
        owner = repo_data["fullName"].split("/")[0]
        if owner and len(owner) < 30:
            client = owner

    # 6. Role
    stack = repo_data.get("stack") or {}
    if stack.get("mobile"):
        role = "Mobile Developer"
    elif stack.get("frontend") and stack.get("backend"):
        role = "Full-Stack Developer"
    elif stack.get("frontend"):
        role = "Frontend Developer"
    elif stack.get("backend"):
        role = "Backend Developer"
    else:
        role = "Developer"

    # 7. Completed date
    completed_date = (repo_data.get("pushedAt") or "")[:10] or datetime.now().strftime("%Y-%m-%d")

    # 8. Strategic pillars — only what the project's author actually wrote.
    #    A blank field is better than invented marketing copy.
    pillars = _readme_sections(repo_data.get("readmeSnippet") or "")
    problem = pillars.get("problem", "")
    target_audience = pillars.get("targetAudience", "")
    solution = pillars.get("solution", "")
    why_now = pillars.get("whyNow", "")

    return {
        "name": name,
        "description": description,
        "summary": summary,
        "problem": problem,
        "targetAudience": target_audience,
        "target_audience": target_audience,
        "solution": solution,
        "whyNow": why_now,
        "why_now": why_now,
        "category": category,
        "client": client,
        "field": field,
        "role": role,
        "completedDate": completed_date,
        "technologies": all_techs,
        "theme": website_data.get("theme", {}),
        "aiGenerated": False,
    }


def _parse_llm_json(text: str) -> dict | None:
    """Robustly extracts and parses a JSON dictionary from LLM responses."""
    if not text:
        return None
    # Strip markdown code blocks if present
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.MULTILINE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip(), flags=re.MULTILINE)

    # 1. Try direct parse
    try:
        data = json.loads(cleaned.strip())
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 2. Extract substring between first { and last }
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            if isinstance(data, dict):
                return data
        except Exception:
            pass

    return None


async def _call_llm_provider(
    provider: str,
    api_key: str,
    model: str,
    prompt: str,
    timeout: float = 30.0,
) -> dict | None:
    """Call a single LLM provider with retry and return parsed JSON or None."""
    from app.magic.retry import RetryConfig, retry_async

    llm_retry = RetryConfig(max_retries=3, base_delay=2.0, max_delay=30.0)

    async def _fetch() -> dict | None:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "groq":
                res = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.4,
                        "response_format": {"type": "json_object"},
                    },
                )
                if res.status_code in (401, 403):
                    return None
                res.raise_for_status()
                data = res.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                return _parse_llm_json(content)

            elif provider == "together":
                res = await client.post(
                    "https://api.together.xyz/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.4,
                    },
                )
                if res.status_code in (401, 403):
                    return None
                res.raise_for_status()
                data = res.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                return _parse_llm_json(content)

            elif provider == "huggingface":
                res = await client.post(
                    f"https://api-inference.huggingface.co/models/{model}",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "inputs": prompt,
                        "parameters": {
                            "max_new_tokens": 1500,
                            "temperature": 0.4,
                            "return_full_text": False,
                        },
                    },
                )
                if res.status_code in (401, 403):
                    return None
                res.raise_for_status()
                data = res.json()
                if isinstance(data, list) and data:
                    content = data[0].get("generated_text", "")
                elif isinstance(data, dict):
                    content = data.get("generated_text", "")
                else:
                    content = str(data)
                return _parse_llm_json(content)

        return None

    try:
        return await retry_async(_fetch, config=llm_retry)
    except Exception as e:
        logger.warning("%s request failed: %s", provider, type(e).__name__)
        return None


def _dashboard_providers() -> list:
    """(provider, key, model) for every provider saved in the dashboard, best model first."""
    from app.database import SessionLocal
    from app.magic.ai_providers import decrypt_key, score_model
    from app.models import AIProvider

    with SessionLocal() as db:
        saved = [(r.id, decrypt_key(r.api_key_encrypted), r.model) for r in db.query(AIProvider)]
    return sorted((p for p in saved if p[1] and p[2]), key=lambda p: -score_model(p[2]))


async def _call_dashboard_providers(prompt: str) -> dict | None:
    from app.magic.ai_providers import chat

    for provider, key, model in _dashboard_providers():
        try:
            data = _parse_llm_json(await asyncio.to_thread(chat, provider, key, model, prompt, 90.0))
            if data:
                return data
        except Exception as e:
            logger.warning("%s %s failed: %s", provider, model, type(e).__name__)
    return None


def _merge_ai_intelligence(base_intelligence: dict, ai_data: dict) -> None:
    target_aud = (
        ai_data.get("targetAudience")
        or ai_data.get("who")
        or ai_data.get("target_audience")
        or base_intelligence["targetAudience"]
    )
    why_now = (
        ai_data.get("whyNow")
        or ai_data.get("why_now")
        or base_intelligence["whyNow"]
    )
    base_intelligence["aiGenerated"] = True
    base_intelligence.update({
        "name": ai_data.get("name") or base_intelligence["name"],
        "summary": ai_data.get("summary") or base_intelligence["summary"],
        "description": ai_data.get("description") or base_intelligence["description"],
        "problem": ai_data.get("problem") or base_intelligence["problem"],
        "targetAudience": target_aud,
        "target_audience": target_aud,
        "solution": ai_data.get("solution") or base_intelligence["solution"],
        "whyNow": why_now,
        "why_now": why_now,
        "category": ai_data.get("category") or base_intelligence["category"],
        "client": ai_data.get("client") or base_intelligence["client"],
        "field": ai_data.get("field") or base_intelligence["field"],
        "role": ai_data.get("role") or base_intelligence["role"],
    })


async def generate_project_intelligence(website_data: dict, repo_data: dict) -> dict:
    """Generates project intelligence with strategic pillars (problem, who, solution, why now, summary).

    Priority order:
      1. Dahl inference (MiniMax M2.7 → GLM 4.5 Flash)
      2. Groq (free tier — llama-3.3-70b-versatile)
      3. Together AI (free tier — Meta-Llama-3.1-8B-Instruct-Turbo)
      4. Hugging Face Inference API (free tier — Meta-Llama-3.1-8B-Instruct)
      5. Google Gemini (failover)
      6. Deterministic rule-based synthesis (always available, no API required)
    """
    base_intelligence = synthesize_project_intelligence(website_data, repo_data)

    from pathlib import Path
    from dotenv import load_dotenv

    # Load from server/.env, parent .env, or system environment
    server_env = Path(__file__).resolve().parents[2] / ".env"
    root_env = Path(__file__).resolve().parents[3] / ".env"
    if server_env.exists():
        load_dotenv(server_env)
    if root_env.exists():
        load_dotenv(root_env)
    load_dotenv()

    dahl_key = (os.getenv("DAHL_API_KEY") or "").strip()
    groq_key = (os.getenv("GROQ_API_KEY") or "").strip()
    together_key = (os.getenv("TOGETHER_API_KEY") or "").strip()
    hf_key = (os.getenv("HUGGINGFACE_API_KEY") or "").strip()
    gemini_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()

    if not any([dahl_key, groq_key, together_key, hf_key, gemini_key, _dashboard_providers()]):
        return base_intelligence

    readme_snippet = (repo_data.get("readmeSnippet") or "")[:4000]
    text_preview = (website_data.get("textPreview") or "")[:1500]
    navigation = website_data.get("navigation") or []
    website_techs = website_data.get("websiteTechnologies") or []
    repo_techs = repo_data.get("technologies") or []

    prompt = f"""You are an elite technology venture strategist, product architect, and portfolio copywriter.
Analyze the following verified facts from a deployed project's website and GitHub repository.

CRITICAL RULES — strictly enforced:
- Every claim must be directly traceable to the source material below (website text, headings, navigation, description, or README).
- Do NOT invent features, users, or pain points that are not evidenced in the source.
- Do NOT use generic filler phrases such as "navigating complex workflows", "disparate data streams", "knowledge workers", "fast-moving product teams", "tedious manual effort", "seamless", "best-in-class", or any phrase that could apply to any product.
- Write specifically about THIS project. If the source says nothing about a field, return "" for it. Never pad.
- Reference actual technologies detected in the stack: {', '.join(repo_techs + website_techs)}.

Project Title: {website_data.get('title') or base_intelligence['name']}
Website Description: {website_data.get('description')}
Website Headings: {website_data.get('headings')}
Website Navigation Labels: {navigation}
Website Body Text (first 1500 chars): {text_preview}
Repository Name: {repo_data.get('fullName')}
Repository Description: {repo_data.get('description')}
Repository README snippet: {readme_snippet}
Architecture: {repo_data.get('architecture')}
Monorepo: {repo_data.get('isMonorepo')} ({repo_data.get('monorepoType')})
Stack Breakdown by Domain: {repo_data.get('stack')}
Subprojects / Packages: {[f"{sp['path']}: {', '.join(sp['technologies'])}" for sp in repo_data.get('subprojects', [])]}
Technologies: {repo_data.get('technologies')}
Languages: {repo_data.get('languages')}
| Website-Detected Technologies: {website_techs}

Produce a thorough, deeply compelling, highly specific project analysis in JSON format with exactly these keys:
- "name": Clean, punchy project title (e.g. {base_intelligence['name']})
- "summary": A crisp 1-2 sentence executive summary of what this specific project does and why it matters
- "description": A thorough, engaging 2-3 paragraph description explaining what the product actually does, its architecture, and real-world value
- "problem": The Problem (Core Friction / Pain Point) — The concrete, real-world pain point this product was built to solve, derived from the site's own framing and copy
- "targetAudience": The Who (Target Audience & Customers) — The specific type of person or business the site is clearly aimed at, inferred from its language, copy, and navigation
- "solution": The Solution & Unique Approach — The specific capabilities and workflows this product provides, naming actual features visible on the site
- "whyNow": Why Now? — Why this product is relevant today, grounded in its actual domain (payments, compliance, education, etc.) — not generic AI trends unless AI is central to this specific product
- "category": Primary category (e.g. AI Workflow Platform, FinTech Engine, Developer Infrastructure, Creative Portfolio)
- "client": Creator or organization
- "field": Primary technical discipline
- "role": Creator role (e.g. Lead Architect & Full-Stack Engineer)

Output ONLY valid JSON matching this schema."""

    # Providers chosen in the dashboard take priority over server environment keys.
    ai_data = await _call_dashboard_providers(prompt)
    if ai_data:
        _merge_ai_intelligence(base_intelligence, ai_data)
        return base_intelligence

    # ── 1. Dahl (top priority) ───────────────────────────────────────────────
    dahl_succeeded = False
    if dahl_key:
        dahl_models = [
            "MiniMaxAI/MiniMax-M2.7",
            "zai-org/GLM-4.5-Flash",
        ]
        for model_name in dahl_models:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    res = await client.post(
                        "https://inference.dahl.global/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {dahl_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": model_name,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                if res.status_code == 200:
                    choices = res.json().get("choices", [])
                    if choices:
                        content = choices[0].get("message", {}).get("content", "")
                        ai_data = _parse_llm_json(content)
                        if ai_data:
                            _merge_ai_intelligence(base_intelligence, ai_data)
                            dahl_succeeded = True
                            break
            except Exception as e:
                logger.warning("Dahl %s failed: %s", model_name, type(e).__name__)
                continue

    # ── 2. Groq (free tier, very fast) ───────────────────────────────────────
    if not dahl_succeeded and groq_key:
        ai_data = await _call_llm_provider("groq", groq_key, "llama-3.3-70b-versatile", prompt)
        if ai_data:
            _merge_ai_intelligence(base_intelligence, ai_data)
            dahl_succeeded = True

    # ── 3. Together AI (free tier) ───────────────────────────────────────────
    if not dahl_succeeded and together_key:
        ai_data = await _call_llm_provider(
            "together", together_key, "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo", prompt
        )
        if ai_data:
            _merge_ai_intelligence(base_intelligence, ai_data)
            dahl_succeeded = True

    # ── 4. Hugging Face Inference API (free tier) ────────────────────────────
    if not dahl_succeeded and hf_key:
        ai_data = await _call_llm_provider(
            "huggingface", hf_key, "meta-llama/Meta-Llama-3.1-8B-Instruct", prompt
        )
        if ai_data:
            _merge_ai_intelligence(base_intelligence, ai_data)
            dahl_succeeded = True

    # ── 5. Gemini (failover) ─────────────────────────────────────────────────
    if not dahl_succeeded and gemini_key:
        gemini_models = [
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
        ]
        for model_name in gemini_models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    res = await client.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json=payload,
                    )
                if res.status_code == 200:
                    candidates = res.json().get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            ai_data = _parse_llm_json(parts[0].get("text", ""))
                            if ai_data:
                                _merge_ai_intelligence(base_intelligence, ai_data)
                                break
            except Exception:
                continue

    return base_intelligence
