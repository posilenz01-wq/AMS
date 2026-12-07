import uuid

from django.db import models, transaction


# =====================================================================
# Shared bases
# =====================================================================

class TimeStampedModel(models.Model):
    """Reusable audit mixin."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Unit(models.TextChoices):
    MM = "mm", "Millimeter"
    INCH = "inch", "Inch"


class Orientation(models.TextChoices):
    PORTRAIT = "portrait", "Portrait"
    LANDSCAPE = "landscape", "Landscape"


# =====================================================================
# Template (identity + label geometry + sheet + printer)
# =====================================================================

class AssetTagTemplate(TimeStampedModel):
    """
    A printable label template. Visual content (barcode, QR, text,
    images) lives in related TagTemplateElement rows, so a template
    can hold any number of elements of any type.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # --- General ---
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    unit = models.CharField(max_length=10, choices=Unit.choices, default=Unit.MM)
    orientation = models.CharField(
        max_length=20, choices=Orientation.choices, default=Orientation.LANDSCAPE
    )

    # --- Label geometry ---
    label_width = models.FloatField(default=50)
    label_height = models.FloatField(default=25)
    background_color = models.CharField(max_length=20, default="#ffffff")

    # --- Sheet / multi-label layout ---
    sheet_label_height = models.FloatField(default=0)
    labels_per_row = models.PositiveIntegerField(default=1)
    sheet_labels_count = models.PositiveIntegerField(default=1)
    margin_top = models.FloatField(default=2)
    margin_bottom = models.FloatField(default=2)
    margin_left = models.FloatField(default=2)
    margin_right = models.FloatField(default=2)
    labels_horizontal_gap = models.FloatField(default=0)

    # --- Printer / media calibration ---
    # Kept as a JSON blob: these are passed straight through to the
    # printer driver, never queried individually, and vary by printer
    # model. Adding a new driver knob no longer needs a migration.
    printer_settings = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Driver passthrough settings, e.g. "
            '{"batch_cut": 0, "cut_after_printing": false, '
            '"print_speed": 0, "print_mirror": false, '
            '"is_continuous": false, "gap_length": 0, '
            '"mark_length": 0, "offset_length": 0}'
        ),
    )

    # --- Status ---
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "asset_tag_templates"
        ordering = ["name"]
        constraints = [
            # DB-level guarantee: at most one default template,
            # even under concurrent writes.
            models.UniqueConstraint(
                fields=["is_default"],
                condition=models.Q(is_default=True),
                name="uniq_default_asset_tag_template",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.is_default:
            with transaction.atomic():
                AssetTagTemplate.objects.filter(is_default=True).exclude(
                    pk=self.pk
                ).update(is_default=False)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# =====================================================================
# Elements (barcode / qrcode / text / image — any number of each)
# =====================================================================

class TagTemplateElement(TimeStampedModel):
    """
    One visual element placed on the label. Position/size are common
    to every element type; type-specific options live in `config`.

    Expected `config` keys by type:
      text:    {"content": "{asset_tag}", "font_name": "Helvetica",
                "font_size": 8, "align": "center", "color": "#000000"}
      barcode: {"symbology": "code128", "show_text": true}
      qrcode:  {"error_correction": "M"}
      image:   {"object_fit": "contain"}   # binary lives in `image_document`
    """

    class ElementType(models.TextChoices):
        BARCODE = "barcode", "Barcode"
        QRCODE = "qrcode", "QR Code"
        TEXT = "text", "Text"
        IMAGE = "image", "Image"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(
        AssetTagTemplate,
        on_delete=models.CASCADE,
        related_name="elements",
    )

    element_type = models.CharField(max_length=20, choices=ElementType.choices)

    # Geometry (in the template's unit)
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    width = models.FloatField(default=10)
    height = models.FloatField(default=10)
    z_index = models.PositiveIntegerField(default=0)

    # Type-specific presentation options
    config = models.JSONField(default=dict, blank=True)

    # For image elements: the file is uploaded through the shared document
    # service (FileUploadMiddleware -> DocumentService), same as every other
    # attachment in the app, rather than a bespoke FileField.
    image_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="tag_template_elements",
        blank=True,
        null=True,
    )

    class Meta:
        db_table = "asset_tag_template_elements"
        ordering = ["z_index", "created_at"]
        indexes = [
            models.Index(fields=["template", "element_type"]),
        ]

    def __str__(self):
        return f"{self.template.name} · {self.element_type} ({self.x},{self.y})"
