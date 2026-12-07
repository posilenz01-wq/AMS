import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager

User = get_user_model()

class AssetRepairHistory(models.Model):
    """
    Model for asset repair history.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="repair_history",
    )
    repair_date = models.DateField(_("Repair Date"))
    ready_date = models.DateField(_("Ready Date"), blank=True, null=True)
    parts_replaced = models.TextField(_("Parts Replaced"), blank=True, null=True)
    repair_cost = models.DecimalField(
        _("Repair Cost"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_repairs",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Repair History")
        verbose_name_plural = _("Asset Repair History")
        ordering = ["-repair_date"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["repair_date"]),
            models.Index(fields=["ready_date"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Repair on {self.repair_date}"
