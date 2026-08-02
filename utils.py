"""
utils.py — Shared utility functions and constants.

Centralizes file-validation helpers and upload folder config
used by app.py and other modules.
"""

import os

# ============================================================
# Constants
# ============================================================

# Folder to store uploaded resume files
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Allowed file extensions for resume upload
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


# ============================================================
# Helpers
# ============================================================

def allowed_file(filename):
    """
    Check if the uploaded file has an allowed extension.

    Args:
        filename (str): Original filename from upload.

    Returns:
        bool: True if extension is .pdf or .docx.
    """
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS
