"""Find the repository behind an existing project and re-read its technologies."""

import os
import re
from urllib.parse import urlparse

import httpx

from app.magic.github_analyzer import NOISE_LANGUAGES, inspect_github_repo
from app.magic.security import validate_and_normalize_github_url

DEFAULT_OWNER = os.getenv("GITHUB_DEFAULT_OWNER", "jayo14")


def _squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _host(url: str) -> str:
    url = (url or "").strip()
    host = urlparse(url if "//" in url else f"//{url}").netloc.lower()
    return host.removeprefix("www.")


async def _list_repos(client_name: str) -> list:
    """Repositories visible to us: all of the token's, otherwise the public ones."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Devfolio-Magic-Importer/1.0"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
        urls = ["https://api.github.com/user/repos?per_page=100"]
    else:
        owners = {DEFAULT_OWNER}
        if re.fullmatch(r"[A-Za-z0-9-]{1,39}", client_name or ""):
            owners.add(client_name)
        urls = [f"https://api.github.com/users/{o}/repos?per_page=100" for o in owners]

    repos = []
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for url in urls:
            while url:
                res = await client.get(url, headers=headers)
                if res.status_code == 404:
                    break
                if res.status_code != 200:
                    raise RuntimeError(f"GitHub API returned HTTP {res.status_code}; set a valid GITHUB_TOKEN")
                repos += res.json()
                url = res.links.get("next", {}).get("url")
    return repos


def match_repos(repos: list, title: str, slug: str, live_url: str) -> list:
    """Full names of repositories that share the project's live host or name."""
    live, names = _host(live_url), {_squash(title), _squash(slug)} - {""}
    return sorted({
        r["full_name"]
        for r in repos
        if (live and _host(r.get("homepage")) == live) or _squash(r.get("name")) in names
    })


async def detect_technologies(project, github_urls: list) -> list:
    """Technologies across every repository of a project; raises if none can be read."""
    targets = [validate_and_normalize_github_url(u)[1:] for u in github_urls]
    if not targets:
        found = match_repos(await _list_repos(project.client), project.title, project.slug, project.live_url)
        targets = [tuple(full_name.split("/", 1)) for full_name in found]
    if not targets:
        raise LookupError("No matching repository found; enter its GitHub URL")

    detected = []
    for owner, repo in targets:
        data = await inspect_github_repo(owner, repo)
        if data.get("fetchError"):
            raise RuntimeError(data["fetchError"])
        detected += data["technologies"]
    return detected


def merge_technologies(existing: list, detected: list) -> list:
    """Add newly detected technologies without dropping hand-entered ones."""
    merged = {}
    for tech in [*existing, *detected]:
        if tech not in NOISE_LANGUAGES:
            merged.setdefault(_squash(tech) or tech, tech)
    return list(merged.values())
