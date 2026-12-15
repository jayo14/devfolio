from fastapi import APIRouter, UploadFile, File, HTTPException

from app.cloudinary_storage import upload_image as cloudinary_upload_image

router = APIRouter(tags=["storage"])

ALLOWED_IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".avif"
}


@router.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    filename = file.filename or "upload.png"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}",
        )

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:  # 15 MB limit
        raise HTTPException(status_code=400, detail="File exceeds 15 MB limit")

    result = cloudinary_upload_image(
        data=content,
        filename=filename,
        content_type=file.content_type,
        folder="uploads",
    )

    return result
