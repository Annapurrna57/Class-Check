import os
import uuid
import mimetypes
from pathlib import Path
from werkzeug.utils import secure_filename
from app.config import Config

MIME_MAP = {
    'pdf': 'application/pdf',
    'doc': 'application/msword',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
}

def get_file_extension(filename: str) -> str:
    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower().strip()
    return ''

def is_allowed_file(filename: str) -> bool:
    ext = get_file_extension(filename)
    return ext in Config.ALLOWED_EXTENSIONS

def get_mimetype(filename: str, ext: str = '') -> str:
    if not ext:
        ext = get_file_extension(filename)
    return MIME_MAP.get(ext.lower()) or mimetypes.guess_type(filename)[0] or 'application/octet-stream'

def save_uploaded_file(file_storage, assignment_id: int, student_id: int):
    """
    Validates and saves an uploaded file securely in the backend uploads folder.
    Preserves original filename for database display/download while using a unique internal filename.
    Returns: (stored_filename, original_filename, file_type, file_size)
    """
    raw_name = Path(file_storage.filename).name.strip() if file_storage.filename else ""
    # Remove any dangerous characters like null bytes or path separators
    sanitized_display_name = "".join(c for c in raw_name if c not in '\\/:*?"<>|\0')
    if not sanitized_display_name:
        sanitized_display_name = secure_filename(file_storage.filename) or f"submission_{assignment_id}_{student_id}.bin"

    ext = get_file_extension(sanitized_display_name)
    if not is_allowed_file(sanitized_display_name):
        raise ValueError(
            f"File extension '.{ext}' is not allowed. Supported formats: {', '.join(sorted(Config.ALLOWED_EXTENSIONS)).upper()}"
        )

    # Generate a collision-free safe internal filename
    unique_suffix = uuid.uuid4().hex[:12]
    stored_filename = f"assign_{assignment_id}_stud_{student_id}_{unique_suffix}.{ext}"
    target_path = Config.UPLOAD_FOLDER / stored_filename

    # Ensure upload directory exists
    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

    # Save file and calculate size
    file_storage.save(target_path)
    file_size = target_path.stat().st_size

    # Validate file size (16 MB limit)
    if file_size > Config.MAX_CONTENT_LENGTH:
        if target_path.exists():
            target_path.unlink()
        raise ValueError(f"File size exceeds maximum allowed limit ({Config.MAX_CONTENT_LENGTH // (1024*1024)} MB).")

    return stored_filename, sanitized_display_name, ext, file_size

def remove_stored_file(stored_filename: str):
    """Safely removes an existing stored file if it exists."""
    if not stored_filename:
        return
    try:
        path = (Config.UPLOAD_FOLDER / stored_filename).resolve()
        # Security check: must reside inside UPLOAD_FOLDER
        if path.is_file() and str(path).startswith(str(Config.UPLOAD_FOLDER.resolve())):
            path.unlink()
    except Exception:
        pass
