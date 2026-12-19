from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Project

router = APIRouter(tags=["sitemap"])
SITE_URL = "https://www.codegallantx.tech"


@router.get("/sitemap-projects.xml")
def project_sitemap(db: Session = Depends(get_db)):
    """One entry per published project, so new work is indexed without a redeploy."""
    urls = "".join(
        f"<url><loc>{SITE_URL}/work/{escape(slug)}</loc></url>"
        for (slug,) in db.query(Project.slug).order_by(Project.created_at.desc())
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    )
    return Response(xml, media_type="application/xml")
