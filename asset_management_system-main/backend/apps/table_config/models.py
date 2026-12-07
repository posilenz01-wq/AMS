"""
Models for the table_config app.

UserTablePreference: Persists per-user, per-table column/filter preference deltas.
  Only stores the user's overrides (visible, order, width) — not the full schema.
  The schema generator merges these deltas onto the static TableConfig at request time.

  A separate row is maintained per platform (web / mobile), identified via the
  ``requesting-client`` request header — consistent with the rest of the API.
"""
import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.core.managers import CompanyManager

User = get_user_model()


class UserTablePreference(models.Model):
    """
    Persists per-user, per-table, per-platform column preference deltas.

    The ``preferences`` field stores only the user's overrides, keyed by column key:
      {
        "asset_name": {"visible": false, "width": 300},
        "location.name": {"order": 5}
      }
    Columns not present in the dict retain their default values from the static config.
    A separate row is kept for each platform so web and mobile layouts are independent.
    """

    class Platform(models.TextChoices):
        WEB = "web", _("Web")
        MOBILE = "mobile", _("Mobile")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="table_preferences",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="table_preferences",
        verbose_name=_("User"),
    )
    table_name = models.CharField(
        _("Table Name"),
        max_length=100,
        help_text=_("Slug identifier for the table, e.g. 'asset'"),
    )
    platform = models.CharField(
        _("Platform"),
        max_length=10,
        choices=Platform.choices,
        default=Platform.WEB,
        help_text=_("Client platform that owns this preference row (web or mobile)"),
    )
    view_name = models.CharField(
        _("View Name"),
        max_length=100,
        default="default",
        help_text=_(
            "Named view slot for this preference row. "
            "'default' is the reserved base view; cloned views carry user-supplied names."
        ),
    )
    # Delta-only storage: {col_key: {visible?: bool, order?: int, width?: int}}
    preferences = models.JSONField(
        _("Preferences"),
        default=dict,
        help_text=_("Column-level override deltas keyed by column key"),
    )

    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Table Preference")
        verbose_name_plural = _("User Table Preferences")
        ordering = ["user__email", "table_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "user", "table_name", "platform", "view_name"],
                name="unique_user_table_pref_platform_view",
            )
        ]
        indexes = [
            models.Index(
                fields=["user", "table_name", "platform", "view_name"],
                name="idx_table_pref_user_table",
            ),
            models.Index(fields=["company"], name="idx_table_pref_company"),
        ]

    def __str__(self):
        """Return a human-readable identifier: '<user> — <table_name> (<platform>) [<view_name>]'."""
        return f"{self.user} — {self.table_name} ({self.platform}) [{self.view_name}]"
