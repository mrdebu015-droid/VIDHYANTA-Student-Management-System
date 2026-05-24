"""Secure file uploads under static/uploads."""
import os
import uuid
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = frozenset({
    'pdf', 'png', 'jpg', 'jpeg', 'gif', 'webp', 'txt', 'md',
    'py', 'js', 'html', 'css', 'java', 'cpp', 'c', 'h', 'zip',
    'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'csv', 'json',
})


def allowed_file(filename):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[-1].lower()
    return ext in ALLOWED_EXTENSIONS


def ensure_upload_dirs(static_root):
    """Create static/uploads subfolders if missing."""
    base = os.path.join(static_root, 'uploads')
    for sub in ('submissions', 'assignments', 'misc'):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    return base


def save_upload(file_storage, static_root, subfolder='misc'):
    """
    Save Werkzeug FileStorage under static/uploads/{subfolder}.
    Returns dict: original_filename, stored_filename, relative_url_path (for url_for('static', filename=...))
    """
    if not file_storage or not file_storage.filename:
        return None
    raw_name = secure_filename(file_storage.filename)
    if not raw_name or not allowed_file(raw_name):
        return None
    ext = raw_name.rsplit('.', 1)[-1].lower()
    unique = f"{uuid.uuid4().hex}.{ext}"
    ensure_upload_dirs(static_root)
    dest_dir = os.path.join(static_root, 'uploads', subfolder)
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, unique)
    file_storage.save(dest_path)
    rel = f"uploads/{subfolder}/{unique}"
    return {
        'original_filename': file_storage.filename,
        'stored_filename': unique,
        'relative_static_path': rel.replace('\\', '/'),
        'mimetype': getattr(file_storage, 'mimetype', None) or 'application/octet-stream',
    }
