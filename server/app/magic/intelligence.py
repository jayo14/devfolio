from datetime import datetime
import json
import os
import re
import httpx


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

_FIELD_ROLE_HINTS = {
    "Artificial Intelligence": "Lead AI Architect & Full-Stack Engineer",
    "Web3 / Blockchain": "Lead Web3 Architect & Full-Stack Engineer",
    "FinTech": "Lead FinTech Architect & Full-Stack Engineer",
    "E-Commerce": "Lead E-Commerce Architect & Full-Stack Engineer",
    "HealthTech": "Lead HealthTech Architect & Full-Stack Engineer",
    "EdTech": "Lead EdTech Architect & Full-Stack Engineer",
    "Product Design & Development": "Lead Product Architect & Full-Stack Engineer",
    "Developer Infrastructure": "DevOps & Platform Engineer",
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
            best_category = _FIELD_ROLE_HINTS.get(field, "Web Application")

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


def _domain_from_text(text_corpus: str) -> str:
    """Pick a short, honest domain phrase from project text."""
    for domain, keywords in _FIELD_KEYWORDS.items():
        for kw in keywords:
            if kw in text_corpus:
                return domain.lower().replace(" & ", " ")
    return "modern software development"


def synthesize_project_intelligence(website_data: dict, repo_data: dict) -> dict:
    """Combines verified website facts and repository analysis into structured
    project intelligence.  Produces specific, project-grounded copy rather than
    generic templates when no LLM is available.
    """
    # 1. Clean project name
    name = _clean_name(
        repo_data.get("name")
        or website_data.get("title")
        or "Featured Project"
    )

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
        # Build an honest, specific description from what we actually know
        parts = []
        if heading_text:
            parts.append(heading_text[:200])
        if web_desc:
            parts.append(web_desc[:200])
        description = ". ".join(p for p in parts if p) or (
            f"{name} is a software project built with a focus on "
            "delivering a clean user experience and reliable architecture."
        )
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
    role = _FIELD_ROLE_HINTS.get(field, "Design & Full-Stack Development")

    # 7. Completed date
    completed_date = datetime.now().strftime("%Y-%m-%d")

    # 8. Strategic pillars — derived from actual content, not generic templates
    domain = _domain_from_text(text_corpus)
    tech_highlights = ", ".join(all_techs[:4]) if all_techs else "modern web technologies"
    first_heading = headings[0] if headings else ""

    # Problem — ground it in what the project actually frames as a pain point
    if heading_text and len(heading_text) > 10:
        # Use the first meaningful heading as the anchor for the problem
        problem = (
            f"{name} tackles friction in {domain}. Based on its stated mission "
            f"({heading_text[:120]}), existing approaches leave teams "
            "stitching together fragmented tools instead of shipping."
        )
    elif repo_desc and len(repo_desc) > 15:
        problem = (
            f"{name} addresses a specific pain point in {domain}: "
            f"{repo_desc[:120]} — existing solutions force teams to "
            "stitch together fragmented tools rather than delivering a cohesive workflow."
        )
    else:
        problem = (
            f"{name} solves real friction in {domain} by unifying fragmented "
            f"tooling ({tech_highlights}) into one coherent workflow, removing "
            "the manual workarounds that slow teams down."
        )

    # Target audience — ground it in actual navigation/headings language
    audience_candidates = [t for t in navigation if any(
        k in t.lower() for k in ("team", "developer", "engineer", "founder",
                                 "startup", "enterprise", "business", "student",
                                 "creator", "designer", "product")
    )]
    if audience_candidates:
        target_audience = (
            f"{name} is built for {audience_candidates[0].lower()} and "
            f"practitioners working in {domain} who need a purpose-built, "
            "reliable platform rather than a generic one-size-fits-all tool."
        )
    else:
        target_audience = (
            f"Teams and practitioners working in {domain} who need a "
            f"purpose-built platform for {tech_highlights.split(', ')[0] if all_techs else 'their workflow'}, "
            "rather than a generic one-size-fits-all tool."
        )

    # Solution — name actual features visible on the site
    feature_keywords = [t for t in headings + navigation if any(
        k in t.lower() for k in ("dashboard", "api", "auth", "payment", "upload",
                                 "analytics", "workflow", "automation", "agent",
                                 "model", "deploy", "monitor", "track", "manage")
    )]
    if feature_keywords:
        features = ", ".join(feature_keywords[:3])
        solution = (
            f"{name} provides a unified system powered by {tech_highlights}, "
            f"featuring {features}. It combines an intuitive interface with "
            "resilient, end-to-end execution so teams ship faster without "
            "stitching together brittle integrations."
        )
    else:
        solution = (
            f"{name} introduces a unified system powered by {tech_highlights}, "
            "combining an intuitive interface with resilient, end-to-end "
            "execution so teams can ship faster without stitching together "
            "brittle integrations."
        )

    # Why now — ground it in actual domain signals
    if any(k in text_corpus for k in ("ai", "llm", "agent", "machine learning", "model")):
        why_now = (
            f"Rapid advances in foundation models and agent frameworks make "
            f"{name}'s AI-driven approach practical, reliable, and "
            "cost-effective to run in production today."
        )
    elif any(k in text_corpus for k in ("web3", "blockchain", "crypto", "smart contract", "defi")):
        why_now = (
            f"Blockchain infrastructure and smart-contract tooling have "
            f"matured enough to make {name}'s domain approach viable "
            "for production use today."
        )
    elif any(k in text_corpus for k in ("payment", "fintech", "finance", "billing", "transaction")):
        why_now = (
            f"Modern payment APIs and embedded finance infrastructure make "
            f"{name}'s approach to {domain} practical and cost-effective today."
        )
    elif any(k in text_corpus for k in ("education", "course", "student", "learning", "classroom")):
        why_now = (
            f"The shift to digital learning platforms makes "
            f"{name}'s approach to {domain} timely and accessible today."
        )
    else:
        why_now = (
            f"The convergence of modern frontend frameworks ({tech_highlights}) "
            f"and reliable backend infrastructure makes now the right window "
            f"to deliver {name} with responsive, production-grade reliability."
        )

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
        "technologies": all_techs[:12],
        "theme": website_data.get("theme", {}),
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
    except Exception:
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

    if not any([dahl_key, groq_key, together_key, hf_key, gemini_key]):
        return base_intelligence

    readme_snippet = (repo_data.get("readmeSnippet") or "")[:1500]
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
- Write specifically about THIS project. If the source is sparse on a field, write a short honest sentence rather than padding with vague language.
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

    results = {}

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
            except Exception:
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
