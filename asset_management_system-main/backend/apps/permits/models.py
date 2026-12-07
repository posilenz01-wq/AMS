import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

User = get_user_model()

class Permit(models.Model):

    class PermitType(models.TextChoices):
        ASSET_TRANSFER = "AT", _("Asset Transfer")
        ASSET_DISPOSAL = "AD", _("Asset Disposal")
        ACTIVITY = "AC", _("Activity")

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    permit_number = models.CharField(
        _("Permit Number"),
        max_length=50,
        unique=True,
        help_text=_("Example: GWC-PER-AT-2026-000001"),
    )

    permit_type = models.CharField(
        _("Permit Type"),
        max_length=2,
        choices=PermitType.choices,
    )

    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="permits",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )

    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="permits",
        verbose_name=_("Document"),
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        _("Created Date"),
        auto_now_add=True,
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_permits",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = _("Permit")
        verbose_name_plural = _("Permits")
        ordering = ["-created_at"]

    def __str__(self):
        return self.permit_number