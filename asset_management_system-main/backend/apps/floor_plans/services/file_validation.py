"""
File validation service for floor plans.
"""

import os
import magic
from typing import Dict
from django.core.files.uploadedfile import UploadedFile
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from PIL import Image
import logging
from apps.documents.models import Document

logger = logging.getLogger(__name__)


class FloorPlanFileValidationService:
    """
    Validates floor plan files (images and PDFs) before processing.
    """

    SUPPORTED_FORMATS = {
        'pdf': {
            'extensions': ['.pdf'],
            'mime_types': ['application/pdf'],
            'max_size_mb': 5,
            'min_size_kb': 100,
        },
        'image': {
            'extensions': ['.jpg', '.jpeg', '.png'],
            'mime_types': ['image/jpeg', 'image/png'],
            'max_size_mb': 5,
            'min_size_kb': 100,
            'min_width': 400,
            'min_height': 300,
        },
    }

    @classmethod
    def validate(cls, document: Document) -> Dict:
        """
        Validate a floor plan file.

        Returns a dict with validation results and file metadata.
        Raises ValidationError on failure.
        """
        try:
            uploaded_file = document.get_django_fileobject()

            cls._validate_file_exists(uploaded_file)

            file_extension = cls._get_extension(uploaded_file.name)
            mime_type      = cls._get_mime_type(uploaded_file)
            file_format    = cls._validate_format(file_extension, mime_type)

            cls._validate_size(uploaded_file.size, file_format)
            cls._validate_security(uploaded_file, mime_type)

            if file_format == 'image':
                metadata = cls._validate_image(uploaded_file)
            else:
                metadata = cls._validate_pdf(uploaded_file)

            return {
                'valid': True,
                'file_format': file_format,
                'mime_type': mime_type,
                'file_extension': file_extension,
                'file_size': uploaded_file.size,
                'metadata': metadata,
            }

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during floor plan validation: {e}")
            raise ValidationError(_('File validation failed due to an unexpected error'))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @classmethod
    def _validate_file_exists(cls, uploaded_file: UploadedFile) -> None:
        if not uploaded_file:
            raise ValidationError(_('No file provided'))
        if not uploaded_file.name:
            raise ValidationError(_('File name is required'))
        if uploaded_file.size == 0:
            raise ValidationError(_('File is empty'))

    @classmethod
    def _get_extension(cls, filename: str) -> str:
        return os.path.splitext(filename)[1].lower()

    @classmethod
    def _get_mime_type(cls, uploaded_file: UploadedFile) -> str:
        try:
            uploaded_file.seek(0)
            chunk = uploaded_file.read(1024)
            uploaded_file.seek(0)
            return magic.from_buffer(chunk, mime=True)
        except Exception as e:
            logger.warning(f"Could not determine MIME type: {e}")
            return uploaded_file.content_type or 'application/octet-stream'

    @classmethod
    def _validate_format(cls, file_extension: str, mime_type: str) -> str:
        for fmt, cfg in cls.SUPPORTED_FORMATS.items():
            if file_extension in cfg['extensions'] and mime_type in cfg['mime_types']:
                return fmt

        all_extensions = [
            ext
            for cfg in cls.SUPPORTED_FORMATS.values()
            for ext in cfg['extensions']
        ]
        raise ValidationError(
            _('Unsupported file format. Supported formats: %(formats)s') % {
                'formats': ', '.join(all_extensions)
            }
        )

    @classmethod
    def _validate_size(cls, file_size: int, file_format: str) -> None:
        cfg      = cls.SUPPORTED_FORMATS[file_format]
        max_size = cfg['max_size_mb'] * 1024 * 1024
        min_size = cfg['min_size_kb'] * 1024

        if file_size > max_size:
            raise ValidationError(
                _('File size too large. Maximum: %(max)s MB') % {'max': cfg['max_size_mb']}
            )
        if file_size < min_size:
            raise ValidationError(
                _('File size too small. Minimum: %(min)s KB') % {'min': cfg['min_size_kb']}
            )

    @classmethod
    def _validate_image(cls, uploaded_file: UploadedFile) -> Dict:
        from io import BytesIO

        try:
            uploaded_file.seek(0)
            buf = BytesIO(uploaded_file.read())
            uploaded_file.seek(0)

            with Image.open(buf) as img:
                img.verify()

            buf.seek(0)
            with Image.open(buf) as img:
                width, height = img.size
                cfg = cls.SUPPORTED_FORMATS['image']

                if width < cfg['min_width'] or height < cfg['min_height']:
                    raise ValidationError(
                        _('Image too small. Minimum: %(w)sx%(h)s px') % {
                            'w': cfg['min_width'], 'h': cfg['min_height']
                        }
                    )

                metadata = {
                    'width': width,
                    'height': height,
                    'format': img.format,
                    'mode': img.mode,
                    'has_transparency': img.mode in ('RGBA', 'LA') or 'transparency' in img.info,
                }

                try:
                    if hasattr(img, '_getexif') and img._getexif():
                        exif = img._getexif()
                        metadata['exif'] = {
                            k: v for k, v in exif.items()
                            if isinstance(v, (str, int, float))
                        }
                except Exception as e:
                    logger.warning(f"EXIF extraction skipped: {e}")

            return metadata

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Image validation error [{uploaded_file.name}]: {e}")
            raise ValidationError(_('Invalid or corrupted image file.'))

    @classmethod
    def _validate_pdf(cls, uploaded_file: UploadedFile) -> Dict:
        import PyPDF2

        try:
            uploaded_file.seek(0)
            reader = PyPDF2.PdfReader(uploaded_file)
            uploaded_file.seek(0)

            if len(reader.pages) == 0:
                raise ValidationError(_('PDF has no pages'))

            metadata = {
                'page_count': len(reader.pages),
                'encrypted': reader.is_encrypted,
            }

            if reader.metadata:
                info = reader.metadata
                metadata.update({
                    'title':             info.get('/Title', ''),
                    'author':            info.get('/Author', ''),
                    'creator':           info.get('/Creator', ''),
                    'producer':          info.get('/Producer', ''),
                    'creation_date':     str(info.get('/CreationDate', '')),
                    'modification_date': str(info.get('/ModDate', '')),
                })

            first_page = reader.pages[0]
            if hasattr(first_page, 'mediabox'):
                mb = first_page.mediabox
                metadata['width']  = float(mb.width)
                metadata['height'] = float(mb.height)

            return metadata

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"PDF validation error: {e}")
            raise ValidationError(_('Invalid or corrupted PDF file.'))

    @classmethod
    def _validate_security(cls, uploaded_file: UploadedFile, mime_type: str) -> None:
        filename = uploaded_file.name.lower()
        dangerous = ['../', '..\\', '.exe', '.bat', '.cmd', '.scr', '.vbs', '.js']
        if any(p in filename for p in dangerous):
            raise ValidationError(_('Suspicious filename detected'))

        uploaded_file.seek(0)
        header = uploaded_file.read(512)
        uploaded_file.seek(0)

        signatures = {
            'application/pdf':  b'%PDF-',
            'image/jpeg':       b'\xff\xd8\xff',
            'image/png':        b'\x89PNG\r\n\x1a\n',
        }
        expected = signatures.get(mime_type)
        if expected and not header.startswith(expected):
            raise ValidationError(
                _('File content does not match declared type (%(mime)s)') % {'mime': mime_type}
            )

