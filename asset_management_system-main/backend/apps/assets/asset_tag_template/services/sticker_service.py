import re
from io import BytesIO
from math import ceil

from django.core.exceptions import ValidationError

# reportlab is imported inside the methods that use it (generate_pdf,
# _load_element_image, _draw_sticker) rather than here: this module sits on
# the eager views->serializers->services import chain, so a module-level
# import would load reportlab on every Django process start even though it's
# only needed when actually generating a sticker PDF.

from apps.assets.models import Asset

from ..models import AssetTagTemplate

from .barcode import BarcodeGenerator
from .qrcode import QRCodeGenerator


class StickerService:

    # ReportLab only ships the base-14 PDF fonts; map the friendlier names
    # offered in the template designer's font picker onto their closest
    # built-in font family.
    FONT_FAMILY_MAP = {
        "Helvetica": "Helvetica",
        "Arial": "Helvetica",
        "Verdana": "Helvetica",
        "Times New Roman": "Times",
        "Georgia": "Times",
        "Courier": "Courier",
    }

    @classmethod
    def _resolve_font(cls, font_name, bold, italic):
        family = cls.FONT_FAMILY_MAP.get(font_name, "Helvetica")
        if family == "Times":
            if bold and italic:
                return "Times-BoldItalic"
            if bold:
                return "Times-Bold"
            if italic:
                return "Times-Italic"
            return "Times-Roman"
        suffix = ""
        if bold and italic:
            suffix = "-BoldOblique"
        elif bold:
            suffix = "-Bold"
        elif italic:
            suffix = "-Oblique"
        return family + suffix

    @staticmethod
    def _to_mm(value, unit):
        if unit == "inch":
            return value * 25.4
        return value

    @classmethod
    def generate_pdf(
        cls,
        asset_ids,
        template_id,
        copies=1,
        print_type=None,
    ):
        from reportlab.lib.units import mm
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas

        assets = cls._get_assets(asset_ids)

        try:
            template = AssetTagTemplate.objects.prefetch_related(
                "elements", "elements__image_document"
            ).get(
                pk=template_id,
                is_active=True,
            )
        except AssetTagTemplate.DoesNotExist:
            raise ValidationError("Selected template does not exist.")

        # ── Elements to render for this job ────────────────────────────────────
        # print_type, if given, narrows which of the barcode/qrcode elements
        # render (a template may define both); text and image elements are
        # unaffected by it.
        elements = [
            el for el in template.elements.all()
            if el.element_type not in ("barcode", "qrcode") or print_type in (None, el.element_type)
        ]
        has_barcode = any(el.element_type == "barcode" for el in elements)
        has_qrcode = any(el.element_type == "qrcode" for el in elements)

        # ── Pre-generate barcode/QR images per unique asset tag ───────────────
        # Avoids regenerating the same image for every copy of the same asset.
        asset_images: dict = {}
        for asset in assets:
            tag = asset.asset_tag or ""
            if tag not in asset_images:
                entry: dict = {}
                if has_barcode:
                    entry["barcode"] = ImageReader(BarcodeGenerator.generate(tag))
                if has_qrcode:
                    entry["qr"] = ImageReader(QRCodeGenerator.generate(tag))
                asset_images[tag] = entry

        # ── Decode every image element once for all stickers ──────────────────
        image_cache = {
            el.id: cls._load_element_image(el)
            for el in elements
            if el.element_type == "image"
        }

        pdf_buffer = BytesIO()

        unit = template.unit
        lw = cls._to_mm(template.label_width, unit)
        lh = cls._to_mm(template.label_height, unit)

        labels_per_row = template.labels_per_row or 1
        sheet_labels_count = template.sheet_labels_count or 1

        use_sheet_layout = labels_per_row > 1 or sheet_labels_count > 1

        if use_sheet_layout:
            m_top = cls._to_mm(template.margin_top, unit)
            m_bottom = cls._to_mm(template.margin_bottom, unit)
            m_left = cls._to_mm(template.margin_left, unit)
            m_right = cls._to_mm(template.margin_right, unit)
            h_gap = cls._to_mm(template.labels_horizontal_gap, unit)
            v_gap = cls._to_mm(template.sheet_label_height, unit)

            total_stickers = len(assets) * copies
            rows = ceil(total_stickers / labels_per_row)

            sheet_width = m_left + labels_per_row * lw + (labels_per_row - 1) * h_gap + m_right
            sheet_height = m_top + rows * lh + (rows - 1) * v_gap + m_bottom

            page_size = (sheet_width * mm, sheet_height * mm)

            pdf = canvas.Canvas(pdf_buffer, pagesize=page_size)
            pdf.setTitle("Asset Stickers")

            sticker_index = 0
            for asset in assets:
                tag = asset.asset_tag or ""
                images = asset_images.get(tag, {})
                for _ in range(copies):
                    col = sticker_index % labels_per_row
                    row = sticker_index // labels_per_row

                    x_origin = m_left + col * (lw + h_gap)
                    y_origin = sheet_height - m_top - (row + 1) * lh - row * v_gap

                    cls._draw_sticker(
                        pdf=pdf,
                        asset=asset,
                        template=template,
                        elements=elements,
                        barcode_image=images.get("barcode"),
                        qr_image=images.get("qr"),
                        image_cache=image_cache,
                        x_offset=x_origin * mm,
                        y_offset=y_origin * mm,
                    )
                    sticker_index += 1

            pdf.save()

        else:
            if template.orientation == "portrait":
                page_size = (lw * mm, lh * mm)
            else:
                page_size = (lh * mm, lw * mm)

            pdf = canvas.Canvas(pdf_buffer, pagesize=page_size)
            pdf.setTitle("Asset Stickers")

            for asset in assets:
                tag = asset.asset_tag or ""
                images = asset_images.get(tag, {})
                for _ in range(copies):
                    cls._draw_sticker(
                        pdf=pdf,
                        asset=asset,
                        template=template,
                        elements=elements,
                        barcode_image=images.get("barcode"),
                        qr_image=images.get("qr"),
                        image_cache=image_cache,
                    )
                    pdf.showPage()

            pdf.save()

        pdf_buffer.seek(0)

        return pdf_buffer

    @classmethod
    def _get_assets(cls, asset_ids):
        # select_related avoids an N+1 query when _get_display_text accesses asset_category
        asset_map = {
            a.pk: a
            for a in Asset.objects.filter(pk__in=asset_ids).select_related("asset_category")
        }

        assets = []
        for asset_id in asset_ids:
            asset = asset_map.get(asset_id)
            if asset is None:
                raise ValidationError(f"Asset {asset_id} does not exist.")
            assets.append(asset)

        return assets

    @staticmethod
    def _load_element_image(element) -> "ImageReader | None":
        """Decode and cache an image element's file once per PDF generation."""
        from reportlab.lib.utils import ImageReader

        document = element.image_document
        if not document:
            return None
        try:
            data = document.storage_manager.open(document.file_path)
            return ImageReader(BytesIO(data))
        except Exception:
            return None

    @staticmethod
    def _get_display_text(asset, template_text):
        text = (
            template_text
            .replace("{asset_tag}", asset.asset_tag or "")
            .replace("{asset_name}", asset.asset_name or "")
            .replace("{serial_number}", asset.serial_number or "")
            .replace("{category}", getattr(getattr(asset, "asset_category", None), "name", ""))
        )
        text = re.sub(r'(\s*\|\s*){2,}', ' | ', text)
        text = re.sub(r'^[\s|]+|[\s|]+$', '', text)
        return text

    @classmethod
    def _draw_sticker(
        cls,
        pdf,
        asset,
        template,
        elements,
        barcode_image=None,
        qr_image=None,
        image_cache=None,
        x_offset=0,
        y_offset=0,
    ):
        from reportlab.lib.colors import HexColor
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics

        image_cache = image_cache or {}
        unit = template.unit
        lw = cls._to_mm(template.label_width, unit)
        lh = cls._to_mm(template.label_height, unit)

        # Clip all drawing to the label rectangle so nothing bleeds outside.
        pdf.saveState()
        clip = pdf.beginPath()
        clip.rect(x_offset, y_offset, lw * mm, lh * mm)
        pdf.clipPath(clip, stroke=0, fill=0)

        # Background colour
        pdf.setFillColor(HexColor(template.background_color))
        pdf.rect(x_offset, y_offset, lw * mm, lh * mm, fill=1, stroke=0)

        for el in elements:
            ex = x_offset + cls._to_mm(el.x, unit) * mm
            ey = y_offset + cls._to_mm(el.y, unit) * mm
            ew = cls._to_mm(el.width, unit) * mm
            eh = cls._to_mm(el.height, unit) * mm
            config = el.config or {}

            if el.element_type == "barcode":
                if barcode_image:
                    pdf.drawImage(
                        barcode_image, ex, ey, width=ew, height=eh,
                        preserveAspectRatio=True, mask="auto",
                    )

            elif el.element_type == "qrcode":
                if qr_image:
                    pdf.drawImage(
                        qr_image, ex, ey, width=ew, height=eh,
                        preserveAspectRatio=True, mask="auto",
                    )

            elif el.element_type == "text":
                text = cls._get_display_text(asset, config.get("content", ""))
                if not text:
                    continue

                font_name = cls._resolve_font(
                    config.get("font_name"),
                    bool(config.get("bold")),
                    bool(config.get("italic")),
                )
                font_size = float(config.get("font_size") or 8)
                align = config.get("align") or "center"
                color = config.get("color") or "#000000"

                text_width = pdfmetrics.stringWidth(text, font_name, font_size)
                if text_width > ew:
                    font_size = max(4.0, font_size * (ew / text_width) * 0.95)

                pdf.setFont(font_name, font_size)
                pdf.setFillColor(HexColor(color))

                if align == "left":
                    pdf.drawString(ex, ey, text)
                elif align == "right":
                    pdf.drawRightString(ex + ew, ey, text)
                else:
                    pdf.drawCentredString(ex + ew / 2, ey, text)

            elif el.element_type == "image":
                image = image_cache.get(el.id)
                if image:
                    preserve_ar = config.get("object_fit") != "fill"
                    pdf.drawImage(
                        image, ex, ey, width=ew, height=eh,
                        preserveAspectRatio=preserve_ar, mask="auto",
                    )

        pdf.restoreState()
