import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager

User = get_user_model()

class AssetInsurance(models.Model):
    """
    Model for asset insurance information.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="insurance",
    )
    insurance_provider = models.CharField(_("Insurance Provider"), max_length=100)
    insurance_from = models.DateField(_("Insurance From"))
    insurance_to = models.DateField(_("Insurance To"))
    insurance_cost = models.DecimalField(
        _("Insurance Cost"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    claims_value = models.DecimalField(
        _("Claims Value"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_insurance",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Insurance")
        verbose_name_plural = _("Asset Insurance")
        ordering = ["-insurance_to"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["insurance_provider"]),
            models.Index(fields=["insurance_from"]),
            models.Index(fields=["insurance_to"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Insurance until {self.insurance_to}"

