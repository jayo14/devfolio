"""Migrate all existing image URLs (local / S3 / external) to Cloudinary.

Downloads each referenced image, uploads it to Cloudinary, and updates the
matching database column so every project/blog/magic-job image points at a
Cloudinary CDN URL.

Usage:
    cd server
    python migrate_to_cloudinary.py

Requires a working CLOUDINARY_URL (or CLOUDINARY_CLOUD_NAME / API_KEY /
API_SECRET) in server/.env and, for legacy /api/storage/* URLs, the S3/Neon
credentials so the source bytes can be read.
"""
import os
import sys
import mimetypes
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
import httpx

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

load_dotenv(SERVER_DIR / ".env")

from app.database import SessionLocal  # noqa: E402
from app.models import Project, BlogLink, MagicJob  # noqa: E402
from app.storage import get_object_stream  # noqa: E402
from app.cloudinary_storage import (  # noqa: E402
    upload_image,
    upload_from_url,
    is_cloudinary_url,
)

STATIC_DIR = SERVER_DIR / "static"

CLOUDINARY_HOST = "res.cloudinary.com"


def is_cloudinary_url_local(url: str) -> bool:
    if not url:
        return False
    return CLOUDINARY_HOST in url


def extract_storage_key(url: str):
    """Return the S3 object key for a /api/storage/{key} URL, else None."""
    if not url:
        return None
    path = urlparse(url).path
    if path.startswith("/api/storage/"):
        return path[len("/api/storage/"):]
    return None


def extract_static_path(url: str):
    """Return a local Path for a /static/... URL, else None."""
    if not url:
        return None
    path = urlparse(url).path
    if path.startswith("/static/"):
        return STATIC_DIR / path[len("/static/"):]
    return None


def download_external(url: str):
    """Download an external image URL -> (data, filename, content_type)."""
    parsed = urlparse(url)
    filename = os.path.basename(parsed.path) or "image"
    if "." not in filename:
        filename = "image.jpg"
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp.content, filename, resp.headers.get("content-type")


def process_image(url: str):
    """Return a new Cloudinary secure_url for ``url``, or None if no change."""
    # 1) Legacy S3-backed /api/storage/{key}
    key = extract_storage_key(url)
    if key:
        obj = get_object_stream(key)
        if obj:
            data = obj["Body"].read()
            content_type = obj.get("ContentType")
            filename = key.rsplit("/", 1)[-1] or "image"
            result = upload_image(data, filename, content_type, folder="migrated")
            return result["url"]

    # 2) Local static file /static/...
    static_path = extract_static_path(url)
    if static_path and static_path.exists():
        data = static_path.read_bytes()
        content_type, _ = mimetypes.guess_type(str(static_path))
        result = upload_image(data, static_path.name, content_type, folder="migrated")
        return result["url"]

    # 3) External HTTP(S) URL
    if url.startswith("http://") or url.startswith("https://"):
        data, filename, content_type = download_external(url)
        result = upload_image(data, filename, content_type, folder="migrated")
        return result["url"]

    return None


def migrate():
    db = SessionLocal()
    migrated = 0
    skipped = 0
    errors = 0

    try:
        # --- Projects: image_url, slider_image ---
        projects = db.query(Project).all()
        print(f"Found {len(projects)} projects")
        for p in projects:
            for field in ("image_url", "slider_image"):
                url = getattr(p, field)
                if not url or is_cloudinary_url_local(url):
                    skipped += 1
                    continue
                try:
                    new_url = process_image(url)
                    if new_url and new_url != url:
                        setattr(p, field, new_url)
                        migrated += 1
                        print(f"  [Project {p.id}] {field}:")
                        print(f"    {url}")
                        print(f"    -> {new_url}")
                except Exception as e:
                    errors += 1
                    print(f"  [ERROR] Project {p.id} {field}: {e}")

        # --- BlogLinks: cover_image ---
        blogs = db.query(BlogLink).all()
        print(f"Found {len(blogs)} blog links")
        for b in blogs:
            url = b.cover_image
            if not url or is_cloudinary_url_local(url):
                skipped += 1
                continue
            try:
                new_url = process_image(url)
                if new_url and new_url != url:
                    b.cover_image = new_url
                    migrated += 1
                    print(f"  [Blog {b.id}] cover_image:")
                    print(f"    {url}")
                    print(f"    -> {new_url}")
            except Exception as e:
                errors += 1
                print(f"  [ERROR] Blog {b.id}: {e}")

        # --- MagicJobs: desktop_screenshot, mobile_screenshot, mockup_url, logo_url ---
        jobs = db.query(MagicJob).all()
        print(f"Found {len(jobs)} magic jobs")
        for j in jobs:
            for field in ("desktop_screenshot", "mobile_screenshot", "mockup_url", "logo_url"):
                url = getattr(j, field)
                if not url or is_cloudinary_url_local(url):
                    skipped += 1
                    continue
                try:
                    new_url = process_image(url)
                    if new_url and new_url != url:
                        setattr(j, field, new_url)
                        migrated += 1
                        print(f"  [MagicJob {j.id}] {field}:")
                        print(f"    {url}")
                        print(f"    -> {new_url}")
                except Exception as e:
                    errors += 1
                    print(f"  [ERROR] MagicJob {j.id} {field}: {e}")

        db.commit()
        print(f"\nMigration complete: {migrated} migrated, {skipped} skipped (already Cloudinary/empty), {errors} errors")
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
