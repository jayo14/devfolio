import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.magic.intelligence import synthesize_project_intelligence

WEBSITE = {"title": "Chirp — Never miss an assignment again", "description": "Capture class assignments for students."}


def test_no_invented_copy_without_readme_sections():
    result = synthesize_project_intelligence(WEBSITE, {"name": "chirp"})
    for key in ("problem", "targetAudience", "solution", "whyNow"):
        assert result[key] == ""
    assert result["field"] == "EdTech"


def test_readme_sections_fill_pillars():
    readme = "# Chirp\n## The Problem\nDeadlines get **buried** in chats\n## Features\n- Reminders\n"
    result = synthesize_project_intelligence(
        WEBSITE, {"name": "chirp", "readmeSnippet": readme, "pushedAt": "2026-05-01T10:00:00Z"}
    )
    assert result["problem"] == "Deadlines get buried in chats."
    assert result["solution"] == "Reminders."
    assert result["completedDate"] == "2026-05-01"
    assert result["name"] == "Chirp"


def test_refresh_images_updates_only_on_success(monkeypatch):
    from app.routes import magic
    from test_api import client, get_auth_headers

    headers = get_auth_headers()
    project = client.post(
        "/api/projects/",
        json={"title": "Refresh Me", "liveUrl": "https://example.com", "imageUrl": "https://example.com/old.jpg"},
        headers=headers,
    ).json()
    path = f"/api/magic/projects/{project['id']}/refresh-images"
    assert client.post(path).status_code == 401

    def fail(*_):
        raise RuntimeError("Site returned HTTP 404")

    monkeypatch.setattr(magic, "build_project_cover", fail)
    assert client.post(path, headers=headers).status_code == 502
    unchanged = client.get(f"/api/projects/slug/{project['slug']}").json()
    assert unchanged["imageUrl"] == "https://example.com/old.jpg"

    monkeypatch.setattr(magic, "build_project_cover", lambda *_: "https://example.com/new.jpg")
    updated = client.post(path, headers=headers).json()
    assert updated["imageUrl"] == updated["sliderImage"] == "https://example.com/new.jpg"
    client.delete(f"/api/projects/{project['id']}", headers=headers)


def test_project_sitemap_lists_projects():
    from test_api import client, get_auth_headers

    headers = get_auth_headers()
    project = client.post("/api/projects/", json={"title": "Sitemap Entry"}, headers=headers).json()
    res = client.get("/sitemap-projects.xml")
    assert res.headers["content-type"].startswith("application/xml")
    assert f"/work/{project['slug']}</loc>" in res.text
    client.delete(f"/api/projects/{project['id']}", headers=headers)


def test_dependency_names_and_exact_matching():
    from app.magic.github_analyzer import DOMAIN_FRAMEWORKS, dependency_names, matches

    assert {"fastapi", "uvicorn"} <= dependency_names("pyproject.toml", 'dependencies = ["fastapi>=1", "uvicorn[standard]"]')
    assert "flutter_riverpod" in dependency_names("pubspec.yaml", "dependencies:\n  flutter_riverpod: ^2.0")
    assert matches("@radix-ui", "@radix-ui/react-tabs")
    assert not matches("next", "next-themes")
    assert DOMAIN_FRAMEWORKS["web3"]["viem"] == "Viem"


def test_match_repos_and_merge():
    from app.magic.tech_refresh import match_repos, merge_technologies

    repos = [
        {"full_name": "jayo14/chirp-web", "name": "chirp-web", "homepage": "https://www.chirp.dev"},
        {"full_name": "jayo14/Chirp", "name": "Chirp", "homepage": ""},
        {"full_name": "jayo14/other", "name": "other", "homepage": None},
    ]
    assert match_repos(repos, "Chirp", "chirp", "https://chirp.dev/") == ["jayo14/Chirp", "jayo14/chirp-web"]
    assert merge_technologies(["Next.js", "CSS"], ["NextJS", "Redis"]) == ["Next.js", "Redis"]
