import os
import re
import uuid
import mimetypes
from io import BytesIO
from pathlib import Path
from dotenv import load_dotenv
import httpx
import cloudinary
import cloudinary.uploader

SERVER_DIR = Path(__file__).resolve().parent.parent
load_dotenv(SERVER_DIR / ".env")
load_dotenv()

CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
API_KEY = os.getenv("CLOUDINARY_API_KEY")
API_SECRET = os.getenv("CLOUDINARY_API_SECRET")
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL")


def _configure():
    if CLOUDINARY_URL:
        cloudinary.config(cloudinary_url=CLOUDINARY_URL, secure=True)
    elif CLOUD_NAME and API_KEY and API_SECRET:
        cloudinary.config(
            cloud_name=CLOUD_NAME,
            api_key=API_KEY,
            api_secret=API_SECRET,
            secure=True,
        )


_configure()

ALLOWED_IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".avif"
}

CLOUDINARY_HOST = "res.cloudinary.com"


def is_cloudinary_url(url: str) -> bool:
    if not url:
        return False
    return CLOUDINARY_HOST in url


def sanitize_public_id(filename: str, folder: str = "uploads") -> str:
    clean = re.sub(r"[^a-zA-Z0-9_.-]", "_", filename).strip("_") or "file"
    # Drop extension so Cloudinary derives the format from the file itself
    clean = clean.rsplit(".", 1)[0] if "." in clean else clean
    unique = uuid.uuid4().hex[:8]
    return f"{folder}/{unique}_{clean}"


def upload_image(
    data: bytes,
    filename: str,
    content_type: str | None = None,
    folder: str = "uploads",
) -> dict:
    """Upload raw image bytes to Cloudinary and return a result dict.

    The returned ``url`` is the absolute Cloudinary secure CDN URL (no expiry,
    no presigned step needed).
    """
    _configure()
    if not content_type:
        guessed, _ = mimetypes.guess_type(filename)
        content_type = guessed or "application/octet-stream"

    public_id = sanitize_public_id(filename, folder)

    result = cloudinary.uploader.upload(
        BytesIO(data),
        public_id=public_id,
        resource_type="image",
        content_type=content_type,
        folder=folder,
        use_filename=False,
        unique_filename=False,  # public_id already made unique above
    )

    return {
        "public_id": result.get("public_id"),
        "url": result.get("secure_url"),
        "secure_url": result.get("secure_url"),
        "contentType": result.get("content_type", content_type),
        "size": result.get("bytes", len(data)),
        "folder": result.get("folder", folder),
        "format": result.get("format"),
        "width": result.get("width"),
        "height": result.get("height"),
        "etag": result.get("etag"),
    }


def upload_from_url(source_url: str, folder: str = "uploads") -> dict:
    """Download a remote image and upload it to Cloudinary."""
    _configure()
    parsed = source_url.split("?", 1)[0].split("#", 1)[0]
    filename = parsed.rsplit("/", 1)[-1] or "image"
    if "." not in filename:
        filename = "image.jpg"

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(source_url, follow_redirects=True)
        resp.raise_for_status()
        data = resp.content
        content_type = resp.headers.get("content-type")

    return upload_image(data, filename, content_type, folder=folder)


def delete_image(public_id: str):
    """Delete a resource from Cloudinary by public_id."""
    _configure()
    try:
        return cloudinary.uploader.destroy(public_id, resource_type="image")
    except Exception:
        return None


def build_url(public_id: str, **transformations) -> str:
    """Build a (optionally transformed) Cloudinary URL for a public_id."""
    _configure()
    return cloudinary.CloudinaryImage(public_id).build_url(**transformations)
