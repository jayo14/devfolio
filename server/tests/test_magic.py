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
