"""
S3 storage configuration for Asset Management System.
"""

import os

# AWS S3 Configuration
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get(
    "AWS_STORAGE_BUCKET_NAME", "asset-management-system"
)
AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = "private"
AWS_S3_VERIFY = True

# File size limits (in bytes)
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB

# Allowed file types
ALLOWED_DOCUMENT_TYPES = [
    "application/pdf",  # PDF
    "application/msword",  # DOC
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # DOCX
    "application/vnd.ms-excel",  # XLS
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # XLSX
    "text/plain",  # TXT
    "application/zip",  # ZIP
    "application/x-rar-compressed",  # RAR
]

ALLOWED_IMAGE_TYPES = [
    "image/jpeg",  # JPEG, JPG
    "image/png",  # PNG
    "image/gif",  # GIF
    "image/bmp",  # BMP
    "image/tiff",  # TIFF
    "image/webp",  # WEBP
]


# File upload validators
def validate_file_type(file, allowed_types):
    """
    Validate that the file type is allowed.
    """
    if file.content_type not in allowed_types:
        return False
    return True


def validate_file_size(file, max_size=MAX_UPLOAD_SIZE):
    """
    Validate that the file size is within limits.
    """
    if file.size > max_size:
        return False
    return True


def generate_unique_filename(instance, filename):
    """
    Generate a unique filename for uploaded files.
    """
    import uuid
    from pathlib import Path

    ext = Path(filename).suffix
    new_filename = f"{uuid.uuid4().hex}{ext}"

    if hasattr(instance, "asset"):
        # For asset-related files
        asset_id = str(instance.asset.id)
        if instance.__class__.__name__ == "AssetImage":
            return f"assets/{asset_id}/images/{new_filename}"
        elif instance.__class__.__name__ == "AssetDocument":
            return f"assets/{asset_id}/documents/{new_filename}"

    # Default path
    return f"uploads/{new_filename}"
