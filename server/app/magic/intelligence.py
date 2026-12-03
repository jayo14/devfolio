from datetime import datetime
import json
import os
import re
import httpx


def synthesize_project_intelligence(website_data: dict, repo_data: dict) -> dict:
    """Combines verified website facts and repository analysis into structured project intelligence."""
    # 1. Determine clean Project Name
    name = ""
    # Priority: repo name formatted, or website title cleaned
    repo_name = repo_data.get("name", "")
    if repo_name:
        clean_repo_name = re.sub(r"[-_]+", " ", repo_name).title()
        name = clean_repo_name
    elif website_data.get("title"):
        # Strip generic suffixes like " | Home", " - Welcome", " Official Website"
        web_title = website_data.get("title", "")
        clean_title = re.split(r"\s+[\|\-\–\—]\s+", web_title)[0].strip()
        name = clean_title or web_title

    if not name:
        name = "Featured Project"

    # 2. Determine Description
    description = ""
    repo_desc = repo_data.get("description", "").strip()
    web_desc = website_data.get("description", "").strip()

    if repo_desc and len(repo_desc) > 20:
        description = repo_desc
    elif web_desc and len(web_desc) > 20:
        description = web_desc
    elif repo_data.get("readmeSnippet"):
        lines = [line.strip("#* \t") for line in repo_data.get("readmeSnippet", "").split("\n") if line.strip()]
        for line in lines[1:5]:
            if len(line) > 30:
                description = line
                break

    if not description:
        description = f"{name} is a modern digital application designed with a focus on seamless user experience and robust architecture."

    # 3. Determine Field & Category
    technologies = repo_data.get("technologies", [])
    languages = repo_data.get("languages", [])
    all_techs = sorted(list(set(technologies + languages)))

    field = "Full-Stack Development"
    category = "Web Application"

    tech_str = " ".join(all_techs).lower()
    text_corpus = (name + " " + description + " " + tech_str).lower()

    if any(k in text_corpus for k in ["fintech", "finance", "crypto", "banking", "payment"]):
        field = "FinTech"
        category = "Financial Platform"
    elif any(k in text_corpus for k in ["nft", "web3", "blockchain", "solana", "ethereum"]):
        field = "Web3 / Blockchain"
        category = "Decentralized Application"
    elif any(k in text_corpus for k in ["ai", "machine learning", "llm", "gpt", "model"]):
        field = "Artificial Intelligence"
        category = "AI Application"
    elif any(k in text_corpus for k in ["e-commerce", "shop", "store", "cart", "commerce"]):
        field = "E-Commerce"
        category = "Digital Storefront"
    elif any(k in text_corpus for k in ["design", "studio", "portfolio", "creative", "agency"]):
        field = "Product Design & Development"
        category = "Creative Showcase"
    elif "react" in tech_str or "next" in tech_str or "vue" in tech_str:
        field = "Frontend & UI Architecture"
        category = "Web Application"

    # 4. Inferred Client
    client = name
    if repo_data.get("fullName"):
        owner = repo_data["fullName"].split("/")[0]
        if owner and len(owner) < 30:
            client = owner

    # 5. Role
    role = "Design & Full-Stack Development"

    # 6. Completed Date
    completed_date = datetime.now().strftime("%Y-%m-%d")

    # 7. Strategic Pillars (Summary, Problem, Who/Audience, Solution, Why Now)
    summary = web_desc or repo_desc or f"{name} is an innovative solution built to streamline digital workflows and deliver high-performance user experiences."
    if len(summary) > 220:
        summary = summary[:217].rsplit(" ", 1)[0] + "..."

    if "ai" in text_corpus or "agent" in text_corpus or "model" in text_corpus or "llm" in text_corpus:
        problem = "Navigating complex workflows and synthesizing disparate data streams currently requires tedious manual effort, slowing down decision-making and operational throughput."
        target_audience = "Fast-moving product teams, analysts, and knowledge workers seeking automated, intelligent tooling to eliminate repetitive cognitive labor."
        solution = f"{name} leverages intelligent automation and a modular architecture to streamline complex tasks with instant, contextual execution."
        why_now = "Rapid advances in open AI foundation models and developer tooling make intelligent agentic orchestration practical, reliable, and cost-effective today."
    elif "fintech" in text_corpus or "crypto" in text_corpus or "finance" in text_corpus:
        problem = "Fragmented financial systems and legacy interfaces lead to transaction latency, opacity, and excessive overhead for modern digital users."
        target_audience = "Digital-first consumers, financial institutions, and modern businesses demanding secure, real-time transaction rails and clear accounting."
        solution = f"{name} introduces a unified, transparent transaction architecture that guarantees security, speed, and real-time reconciliation."
        why_now = "Global regulatory clarity and the mainstream adoption of instant payment protocols make this the ideal inflection point for modern financial tooling."
    elif "e-commerce" in text_corpus or "shop" in text_corpus or "store" in text_corpus:
        problem = "Traditional online storefronts suffer from slow load times, high bounce rates, and cumbersome checkout flows that reduce buyer conversion."
        target_audience = "Direct-to-consumer merchants and online retail businesses looking to maximize customer conversion, retention, and average order value."
        solution = f"{name} delivers a blazing-fast, headless shopping experience with optimized friction-free conversion paths."
        why_now = "Modern consumers demand sub-second mobile page loads and edge computing now enables global personalization at zero latency penalty."
    else:
        # Dynamic contextual synthesis from project name, description, and technologies
        domain_name = web_desc or repo_desc or "digital workflows"
        tech_highlights = ", ".join(all_techs[:3]) if all_techs else "modern web technologies"
        problem = f"Existing approaches to {name.lower()} remain fragmented across disjointed interfaces, leading to excessive friction, administrative drag, and unpredictable user experiences."
        target_audience = f"Forward-thinking teams and digital professionals seeking a streamlined, purpose-built platform to manage and scale their operations effortlessly."
        solution = f"{name} introduces a unified system powered by {tech_highlights}, combining intuitive interface design with resilient, end-to-end execution."
        why_now = f"The convergence of reactive UI frameworks, low-latency edge computing, and distributed APIs creates the perfect window to deliver {name} with unmatched responsiveness."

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
      1. Dahl inference (MiniMax M2.7 → DeepSeek Flash → GLM 5.3 Flash)
      2. Google Gemini (failover, tried only when all Dahl models fail)
      3. Deterministic rule-based synthesis (always available, no API required)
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
    gemini_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()

    if not dahl_key and not gemini_key:
        return base_intelligence

    readme_snippet = (repo_data.get("readmeSnippet") or "")[:1500]
    text_preview = (website_data.get("textPreview") or "")[:1500]
    navigation = website_data.get("navigation") or []
    prompt = f"""You are an elite technology venture strategist, product architect, and portfolio copywriter.
Analyze the following verified facts from a deployed project's website and GitHub repository.

CRITICAL RULES — strictly enforced:
- Every claim must be directly traceable to the source material below (website text, headings, navigation, description, or README).
- Do NOT invent features, users, or pain points that are not evidenced in the source.
- Do NOT use generic filler phrases such as "navigating complex workflows", "disparate data streams", "knowledge workers", "fast-moving product teams", "tedious manual effort", or any phrase that could apply to any product.
- Write specifically about THIS project. If the source is sparse on a field, write a short honest sentence rather than padding with vague language.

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

    # ── 1. Dahl (top priority) ───────────────────────────────────────────────
    dahl_succeeded = False
    if dahl_key:
        dahl_models = [
            "MiniMaxAI/MiniMax-M2.7",           # MiniMax M2.7
            "deepseek-ai/DeepSeek-V4-Flash-0731",  # DeepSeek Flash
            "zai-org/GLM-5.3-Flash",               # GLM 5.3 Flash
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

    # ── 2. Gemini (failover — only reached when all Dahl models fail) ────────
    if not dahl_succeeded and gemini_key:
        gemini_models = [
            "gemini-2.5-flash-lite",
            "gemini-2.5-flash",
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
