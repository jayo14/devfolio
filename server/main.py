import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base, run_auto_migrations
from app.routes import projects, blogs, auth, magic, upload, contact, sitemap, ai

Base.metadata.create_all(bind=engine)
run_auto_migrations(engine)

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Devfolio Admin API", version="1.0.0")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# CORS origins: the portfolio is served from both codegallantx.tech and
# samueljohn.vercel.app, so both must be allowed or the browser blocks every
# API read from the Vercel domain. CORS_ORIGINS (comma-separated) adds extra
# origins on top of these defaults instead of replacing them, so a stale env
# var on the host can never silently drop a production origin again.
_default_origins = [
    "https://api.codegallantx.tech",
    "https://codegallantx.tech",
    "https://www.codegallantx.tech",
    "https://samueljohn.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def _normalise_origin(origin: str) -> str:
    # Browsers send Origin without a trailing slash or path; match that form
    # so "https://example.com/" in an env var still works.
    return origin.strip().rstrip("/").lower()


_env_origins = os.getenv("CORS_ORIGINS", "").strip()
_configured_origins = list(
    dict.fromkeys(
        _normalise_origin(o)
        for o in [*_default_origins, *_env_origins.split(",")]
        if o.strip()
    )
)


# Registered before CORS so that CORS wraps it: unhandled errors then keep their
# Access-Control-Allow-Origin header and the browser can read the real failure.
@app.middleware("http")
async def json_server_errors(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception:
        logging.getLogger("devfolio").exception("Unhandled error on %s", request.url.path)
        return JSONResponse({"detail": "Internal server error"}, status_code=500)


app.add_middleware(
    CORSMiddleware,
    allow_origins=_configured_origins,
    allow_origin_regex=r"https://(.+\.)?codegallantx\.tech",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Cache preflight results for a day so repeat visits skip the OPTIONS
    # round trip (and its failure mode) entirely.
    max_age=86400,
)

app.include_router(auth.router)
app.include_router(magic.router)
app.include_router(projects.router)
app.include_router(blogs.router)
app.include_router(upload.router)
app.include_router(contact.router)
app.include_router(sitemap.router)
app.include_router(ai.router)


@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok"}
