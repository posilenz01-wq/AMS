import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager

User = get_user_model()

class AssetMaintenanceHistory(models.Model):
    """
    Model for asset maintenance history.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="maintenance_history",
    )
    planned_date = models.DateField(_("Planned Date"))
    actual_date = models.DateField(_("Actual Date"), blank=True, null=True)
    maintenance_cost = models.DecimalField(
        _("Maintenance Cost"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_maintenance",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Maintenance History")
        verbose_name_plural = _("Asset Maintenance History")
        ordering = ["-planned_date"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["planned_date"]),
            models.Index(fields=["actual_date"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Maintenance on {self.planned_date}"
