"""
Upload ki hui original file ko disk par save karna aur wapas dena (View / Download ke liye).

Files data/uploads/<user_id>/<random>.<ext> mein rakhi jaati hain. Disk par naam random hota hai,
user ka diya hua filename kabhi path ka hissa nahi banta, isliye path traversal ka risk nahi.
Mapping (user_id, filename) -> stored_name database.py ke document_files table mein hai.
"""
import logging
import os
import uuid

from app.database import (
    set_document_file, get_document_file, delete_document_file, delete_document_preview,
)
from app.file_extract import extract_text, decode_text, PLAIN_EXTENSIONS

logger = logging.getLogger("documind")

UPLOAD_DIR = os.path.join("data", "uploads")
MAX_PREVIEW_CHARS = 200_000

# Browser ko content sniff na karne dena: txt/md/csv/json hamesha text/plain ke roop mein jaate hain
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".csv": "text/plain; charset=utf-8",
    ".json": "text/plain; charset=utf-8",
}


def _extension(filename):
    return os.path.splitext((filename or "").lower())[1]


def stored_path(user_id, stored_name):
    return os.path.join(UPLOAD_DIR, user_id, stored_name)


def remove_stored(user_id, stored_name):
    try:
        os.remove(stored_path(user_id, stored_name))
    except OSError:
        pass


def _drop_preview(user_id, filename):
    # Original badli ya delete hui to uska convert kiya hua preview PDF bhi purana ho jaata hai
    preview_name = delete_document_preview(user_id, filename)
    if preview_name:
        remove_stored(user_id, preview_name)


def save_original(user_id, filename, content):
    extension = _extension(filename)
    user_dir = os.path.join(UPLOAD_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)

    stored_name = uuid.uuid4().hex + extension
    with open(stored_path(user_id, stored_name), "wb") as file:
        file.write(content)

    content_type = CONTENT_TYPES.get(extension, "application/octet-stream")
    previous = set_document_file(user_id, filename, stored_name, content_type, len(content))

    # Same filename dobara upload hua to purani file aur uska preview hata do
    if previous:
        remove_stored(user_id, previous)
    _drop_preview(user_id, filename)


def get_original(user_id, filename):
    """(path, content_type) ya None agar original file store nahi hai."""
    record = get_document_file(user_id, filename)
    if not record:
        return None
    path = stored_path(user_id, record["stored_name"])
    if not os.path.exists(path):
        return None
    return path, record["content_type"]


def delete_original(user_id, filename):
    stored_name = delete_document_file(user_id, filename)
    if stored_name:
        remove_stored(user_id, stored_name)
    _drop_preview(user_id, filename)


def read_preview_text(user_id, filename):
    """
    PDF ke alawa sab formats ka text preview.
    - txt/md/csv/json: original text (jaisa file mein hai)
    - docx/xlsx/pptx: extracted text (jo AI padhta hai). Ye sirf fallback hai, jab LibreOffice preview na bane.
    Returns (text, truncated, kind) ya None agar original file nahi hai.
    """
    stored = get_original(user_id, filename)
    if not stored:
        return None
    path, _ = stored

    with open(path, "rb") as file:
        content = file.read()

    if _extension(filename) in PLAIN_EXTENSIONS:
        text = decode_text(content)
        kind = "original"
    else:
        text = extract_text(filename, content)
        kind = "extracted"

    truncated = len(text) > MAX_PREVIEW_CHARS
    return text[:MAX_PREVIEW_CHARS], truncated, kind