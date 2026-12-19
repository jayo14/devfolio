"""Re-capture the cover mockup of an existing project from its live site."""

import asyncio
import tempfile
from pathlib import Path

from app.cloudinary_storage import upload_image
from app.magic.screenshot_mockup import capture_web_screenshots, create_mockup_composition
from app.magic.security import validate_public_website_url


def build_project_cover(project_id: str, live_url: str) -> str:
    """Screenshot ``live_url``, composite the mockup and return its Cloudinary URL.

    Raises on any failure, so a caller never replaces a good image with a placeholder.
    """
    url = validate_public_website_url(live_url)
    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        desktop, mobile = asyncio.run(capture_web_screenshots(url, work_dir, allow_fallback=False))
        mockup = work_dir / "mockup.jpg"
        create_mockup_composition(desktop, mobile, mockup, theme={})
        result = upload_image(mockup.read_bytes(), "mockup.jpg", "image/jpeg", folder=f"magic/{project_id}")
    return result["url"]
