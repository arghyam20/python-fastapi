import re
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from app.core.config import get_settings

ALLOWED_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def matches_signature(extension, chunk):
    if extension == ".png":
        return chunk.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in (".jpg", ".jpeg"):
        return chunk.startswith(b"\xff\xd8\xff")
    if extension == ".webp":
        return chunk.startswith(b"RIFF") and chunk[8:12] == b"WEBP"
    return chunk.startswith(b"%PDF-")


def save_upload(file: UploadFile, folder: str):
    settings = get_settings()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", folder):
        raise HTTPException(422, "Folder must contain only letters, numbers, underscores or hyphens")
    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_TYPES or file.content_type != ALLOWED_TYPES[extension]:
        raise HTTPException(415, "Supported files: PNG, JPEG, WebP and PDF")
    root = settings.upload_dir.resolve()
    directory = root / folder
    directory.mkdir(parents=True, exist_ok=True)
    if directory.is_symlink() or directory.resolve().parent != root:
        raise HTTPException(422, "Invalid upload folder")
    filename = f"{uuid4().hex}{extension}"
    target = directory / filename
    size = 0
    try:
        with target.open("xb") as output:
            first = True
            while chunk := file.file.read(64 * 1024):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise HTTPException(413, "File too large")
                if first and not matches_signature(extension, chunk):
                    raise HTTPException(415, "File contents do not match its type")
                first = False
                output.write(chunk)
            if not size:
                raise HTTPException(422, "Empty file")
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally:
        file.file.close()
    return target, f"/uploads/{folder}/{filename}", size


def validate_upload_path(path: str):
    """Allow only existing public files directly inside an upload folder."""
    if not re.fullmatch(
        r"(?:/public)?/uploads/[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}/[a-f0-9]{32}\.(png|jpg|jpeg|webp|pdf)",
        path,
    ):
        raise HTTPException(422, "Image path must reference an existing uploaded file")
    root = get_settings().upload_dir.resolve()
    rel = path.removeprefix("/public").removeprefix("/uploads/")
    target = root / rel
    if (
        target.is_symlink()
        or target.parent.is_symlink()
        or not target.resolve().is_relative_to(root)
        or not target.is_file()
    ):
        raise HTTPException(422, "Image path must reference an existing uploaded file")
