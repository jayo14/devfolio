"""CORS regression tests.

The portfolio is served from both www.codegallantx.tech and
samueljohn.vercel.app. Both origins must pass preflight against
/api/projects/, or the browser blocks the project list from loading.
"""

import os
import sys
from pathlib import Path

# The app refuses to boot without a JWT secret; tests get a throwaway one.
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from fastapi.testclient import TestClient

from main import _configured_origins, app

client = TestClient(app)

PORTFOLIO_ORIGINS = [
    "https://www.codegallantx.tech",
    "https://codegallantx.tech",
    "https://samueljohn.vercel.app",
]


def preflight(origin: str):
    return client.options(
        "/api/projects/",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )


def test_portfolio_origins_are_configured():
    for origin in PORTFOLIO_ORIGINS:
        assert origin in _configured_origins


def test_preflight_allows_portfolio_origins():
    for origin in PORTFOLIO_ORIGINS:
        res = preflight(origin)
        assert res.status_code == 200, (origin, res.text)
        assert res.headers["access-control-allow-origin"] == origin


def test_actual_request_carries_allow_origin():
    for origin in PORTFOLIO_ORIGINS:
        res = client.get("/api/projects/", headers={"Origin": origin})
        assert res.status_code == 200, (origin, res.text)
        assert res.headers["access-control-allow-origin"] == origin


def test_unknown_origin_is_not_allowed():
    res = preflight("https://evil.example.com")
    assert res.headers.get("access-control-allow-origin") != "https://evil.example.com"
