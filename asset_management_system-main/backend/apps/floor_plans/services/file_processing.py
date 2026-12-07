"""
Floor plan processing and storage service.

Responsibilities
----------------
1. Convert the uploaded file (image or PDF) into a working PIL image.
2. Generate preview images and map tiles in a *temporary* directory.
3. Upload every artefact via DocumentService so that multi-tenant
   StorageManager credentials are handled in one place.
4. Attach the resulting Document instances to the FloorPlan / FloorPlanTile
   models through Django's generic-relation fields:
       FloorPlan.preview_document  -> Document
       FloorPlan.original_document -> Document
       FloorPlanTile.tile_document -> Document
"""

import math
import os
import tempfile
import logging
from typing import Dict, Optional, Tuple

from django.core.files.uploadedfile import UploadedFile, InMemoryUploadedFile
from django.utils.translation import gettext_lazy as _
from PIL import Image

# pdf2image is optional — fall back to a white placeholder when absent.
try:
    from pdf2image import convert_from_bytes
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    convert_from_bytes = None  # type: ignore[assignment]

from apps.documents.service import DocumentService   # your existing service
from apps.documents.models import Document, DocumentFileType

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PREVIEW_SIZES: Dict[str, Tuple[int, int]] = {
    'thumbnail': (200, 200),
    'medium':    (800, 600),
    'full':      (1920, 1440),
}

PREVIEW_QUALITY = {
    'thumbnail': 70,
    'medium':    90,
    'full':      100,
}  # JPEG quality for previews

TILE_SIZE      = 256
MAX_ZOOM_LEVELS = 6


# ---------------------------------------------------------------------------
# Internal helpers — all I/O stays inside a TemporaryDirectory
# ---------------------------------------------------------------------------

def _pil_to_uploaded_file(img: Image.Image, filename: str, quality: int = 85) -> InMemoryUploadedFile:
    """Encode a PIL image as JPEG and wrap it in an InMemoryUploadedFile."""
    import io
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True, progressive=True)
    buf.seek(0)
    return InMemoryUploadedFile(
        file=buf,
        field_name=None,
        name=filename,
        content_type='image/jpeg',
        size=buf.getbuffer().nbytes,
        charset=None,
    )


def _to_rgb(img: Image.Image) -> Image.Image:
    if img.mode != 'RGB':
        return img.convert('RGB')
    return img


def _fit_dimensions(img_w: int, img_h: int, box_w: int, box_h: int) -> Tuple[int, int]:
    """Return (width, height) that fits inside box while keeping aspect ratio."""
    ratio = img_w / img_h
    if ratio > box_w / box_h:
        return box_w, max(1, int(box_w / ratio))
    return max(1, int(box_h * ratio)), box_h


# ---------------------------------------------------------------------------
# Preview generation
# ---------------------------------------------------------------------------

# def _generate_previews(img: Image.Image, tmp_dir: str) -> Dict[str, str]:
#     """
#     Write preview JPEGs to *tmp_dir* and return {size_name: abs_path}.
#     """
#     paths: Dict[str, str] = {}
#     for name, (w, h) in PREVIEW_SIZES.items():
#         new_w, new_h = _fit_dimensions(img.width, img.height, w, h)
#         resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
#         path = os.path.join(tmp_dir, f'preview_{name}.jpg')
#         resized.save(path, 'JPEG', quality=85, optimize=True, progressive=True)
#         paths[name] = path
#     return paths

def _generate_previews(img: Image.Image, tmp_dir: str) -> Dict[str, str]:
    """
    Write preview JPEGs to *tmp_dir* and return {size_name: abs_path}.
    """
    paths: Dict[str, str] = {}
    for name, quality in PREVIEW_QUALITY.items():
        if name == 'medium':
            # new_w, new_h = _fit_dimensions(img.width, img.height, w, h)
            # resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            path = os.path.join(tmp_dir, f'preview_{name}.jpg')
            img.save(path, 'JPEG', quality=quality, optimize=True, progressive=True)
            paths[name] = path
    return paths


# ---------------------------------------------------------------------------
# Tile generation
# ---------------------------------------------------------------------------

def _generate_tiles(img: Image.Image, tmp_dir: str) -> Dict:
    """
    Write zoom-level tiles under *tmp_dir*/tiles/ and return tile metadata.
    """
    tiles_root = os.path.join(tmp_dir, 'tiles')
    os.makedirs(tiles_root, exist_ok=True)

    max_dim  = max(img.width, img.height)
    n_zooms  = min(MAX_ZOOM_LEVELS, math.ceil(math.log2(max_dim / TILE_SIZE)) + 1)

    tile_info: Dict = {'tile_size': TILE_SIZE, 'zoom_levels': [], 'total_tiles': 0}
    current = img.copy()

    for zoom in range(n_zooms):
        zoom_dir = os.path.join(tiles_root, str(zoom))
        os.makedirs(zoom_dir, exist_ok=True)

        tiles_x = math.ceil(current.width  / TILE_SIZE)
        tiles_y = math.ceil(current.height / TILE_SIZE)
        count   = 0

        for x in range(tiles_x):
            x_dir = os.path.join(zoom_dir, str(x))
            os.makedirs(x_dir, exist_ok=True)

            for y in range(tiles_y):
                left   = x * TILE_SIZE
                top    = y * TILE_SIZE
                right  = min(left + TILE_SIZE, current.width)
                bottom = min(top  + TILE_SIZE, current.height)

                tile = current.crop((left, top, right, bottom))

                # Pad to full TILE_SIZE so clients get a uniform grid
                if tile.width < TILE_SIZE or tile.height < TILE_SIZE:
                    padded = Image.new('RGB', (TILE_SIZE, TILE_SIZE), 'white')
                    padded.paste(tile, (0, 0))
                    tile = padded

                tile.save(os.path.join(x_dir, f'{y}.jpg'), 'JPEG', quality=80, optimize=True)
                count += 1

        tile_info['zoom_levels'].append({
            'zoom_level':   zoom,
            'image_width':  current.width,
            'image_height': current.height,
            'tiles_x':      tiles_x,
            'tiles_y':      tiles_y,
            'tile_count':   count,
        })
        tile_info['total_tiles'] += count

        if zoom < n_zooms - 1:
            current = current.resize(
                (max(1, current.width // 2), max(1, current.height // 2)),
                Image.Resampling.LANCZOS,
            )

    return tile_info


# ---------------------------------------------------------------------------
# PDF → PIL conversion
# ---------------------------------------------------------------------------

def _pdf_to_pil(uploaded_file: UploadedFile) -> Tuple[Image.Image, bool]:
    """
    Convert the first page of a PDF to a PIL Image.

    Returns (image, converted_successfully).
    Falls back to a white placeholder when pdf2image / poppler is unavailable.
    """
    uploaded_file.seek(0)
    pdf_bytes = uploaded_file.read()
    uploaded_file.seek(0)

    if PDF2IMAGE_AVAILABLE:
        try:
            pages = convert_from_bytes(pdf_bytes, first_page=1, last_page=1, dpi=100, fmt='RGB')
            if pages:
                return pages[0], True
        except Exception as e:
            logger.warning(f"pdf2image conversion failed, using placeholder: {e}")

    # Placeholder — signal to callers that real conversion did not happen
    placeholder = Image.new('RGB', (800, 600), 'white')
    return placeholder, False


# ---------------------------------------------------------------------------
# Main processing service
# ---------------------------------------------------------------------------

class FloorPlanProcessingService:
    """
    Orchestrates validation → image conversion → preview/tile generation →
    upload via DocumentService.

    Usage
    -----
        result = FloorPlanProcessingService.process(
            storage_manager=manager,   # tenant-scoped StorageManager
            uploaded_file=request.FILES['file'],
            validation_result=validation_result,  # from FloorPlanFileValidationService
            floor_plan=floor_plan_instance,
            uploaded_by=request.user,
        )

        floor_plan.original_document = result['original_document']
        floor_plan.preview_document  = result['preview_document']
        floor_plan.save()

        # Persist tile documents
        for tile_doc_info in result['tile_documents']:
            FloorPlanTile.objects.create(
                floor_plan=floor_plan,
                tile_document=tile_doc_info['document'],
                zoom_level=tile_doc_info['zoom'],
                tile_x=tile_doc_info['x'],
                tile_y=tile_doc_info['y'],
            )
    """

    @classmethod
    def process(
        cls,
        storage_manager,
        original_document: Document,
        validation_result: Dict,
        floor_plan,                   # FloorPlan model instance
        uploaded_by,
        generate_previews: bool = True,
        generate_tiles: bool = False,
    ) -> Dict:
        """
        Full processing pipeline inside a single TemporaryDirectory.

        Returns
        -------
        {
            'original_document': Document,
            'preview_document':  Document,     # 'medium' preview
            'tile_documents': [
                {'document': Document, 'zoom': int, 'x': int, 'y': int},
                ...
            ],
            'tile_info':   dict,   # zoom-level metadata
            'metadata':    dict,   # image/pdf metadata
            'fallback_pdf': bool,  # True when pdf2image was unavailable
        }
        """
        # file_format = validation_result['file_format']    # 'image' or 'pdf' : Depreciated
        file_format = original_document.file_type
        uploaded_by = uploaded_by or floor_plan.created_by or None  # Celery tasks may pass None

        uploaded_file = original_document.get_django_fileobject()

        preview_doc = None
        tile_info = {}
        tile_documents = []

        with tempfile.TemporaryDirectory(prefix='floorplan_') as tmp_dir:
            # ---- 1. Get a working PIL image --------------------------------
            img, pdf_converted = cls._to_pil_image(uploaded_file, file_format)

            # ---- 2. Generate previews and Upload medium preview (the one stored on FloorPlan)  -----------------
            if generate_previews:
                preview_paths = _generate_previews(img, tmp_dir)
                
                preview_doc = cls._upload_preview(
                    storage_manager, preview_paths['medium'],
                    floor_plan, uploaded_by, size_label='medium'
                )

            # ---- 3. Generate tiles in tmp_dir and Upload all tiles ---------------------------------------
            if generate_tiles:
                tile_info     = _generate_tiles(img, tmp_dir)
                
                tile_documents = cls._upload_tiles(
                    storage_manager, tmp_dir, tile_info, floor_plan, uploaded_by
                    )

            return {
                'original_document': original_document,
                'preview_document':  preview_doc,
                'tile_documents':    tile_documents,
                'tile_info':         tile_info,
                'metadata': {
                    'width':          img.width,
                    'height':         img.height,
                    'aspect_ratio':   round(img.width / img.height, 3),
                    'fallback_pdf':   file_format != DocumentFileType.IMAGE and not pdf_converted,
                    **validation_result.get('metadata', {}),
                },
            }

    # ------------------------------------------------------------------
    # Step helpers
    # ------------------------------------------------------------------

    @classmethod
    def _to_pil_image(
        cls, uploaded_file: UploadedFile, file_format: str
    ) -> Tuple[Image.Image, bool]:
        """Return (RGB PIL image, pdf_converted_flag)."""
        if file_format == DocumentFileType.IMAGE:
            uploaded_file.seek(0)
            img = _to_rgb(Image.open(uploaded_file))
            uploaded_file.seek(0)
            return img, False

        # PDF
        img, converted = _pdf_to_pil(uploaded_file)
        return _to_rgb(img), converted

    @classmethod
    def _upload_original(
        cls, storage_manager, uploaded_file: UploadedFile, floor_plan, uploaded_by
    ) -> Document:
        uploaded_file.seek(0)
        return DocumentService.upload_document(
            manager=storage_manager,
            file_obj=uploaded_file,
            uploaded_by=uploaded_by,
            related_object=floor_plan,
            raise_exception=True,
        )

    @classmethod
    def _upload_preview(
        cls,
        storage_manager,
        preview_path: str,
        floor_plan,
        uploaded_by,
        size_label: str,
    ) -> Document:
        return DocumentService.upload_document_from_path(
            manager=storage_manager,
            file_path=preview_path,
            uploaded_by=uploaded_by,
            related_object=floor_plan,
            raise_exception=True,
        )

    @classmethod
    def _upload_tiles(
        cls,
        storage_manager,
        tmp_dir: str,
        tile_info: Dict,
        floor_plan,
        uploaded_by,
    ) -> list:
        """
        Walk the tiles directory and upload each tile via DocumentService.

        Returns a list of dicts:
            [{'document': Document, 'zoom': int, 'x': int, 'y': int}, ...]
        """
        tiles_root = os.path.join(tmp_dir, 'tiles')
        results    = []

        for zoom_meta in tile_info['zoom_levels']:
            zoom = zoom_meta['zoom_level']

            for x in range(zoom_meta['tiles_x']):
                for y in range(zoom_meta['tiles_y']):
                    tile_path = os.path.join(tiles_root, str(zoom), str(x), f'{y}.jpg')

                    if not os.path.exists(tile_path):
                        logger.warning(f"Expected tile not found: {tile_path}")
                        continue

                    doc = DocumentService.upload_document_from_path(
                        manager=storage_manager,
                        file_path=tile_path,
                        uploaded_by=uploaded_by,
                        raise_exception=True,
                    )

                    results.append({'document': doc, 'zoom': zoom, 'x': x, 'y': y})

        return results


# ---------------------------------------------------------------------------
# Capability check (useful for admin / health-check endpoints)
# ---------------------------------------------------------------------------

def get_pdf_processing_capabilities() -> Dict:
    return {
        'pdf2image_available': PDF2IMAGE_AVAILABLE,
        'pypdf2_available':    True,
        'fallback_processing': not PDF2IMAGE_AVAILABLE,
    }