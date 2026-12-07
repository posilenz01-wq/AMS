"""
Models for the reporting app.
"""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager

User = get_user_model()


class DashboardChartTypes(models.TextChoices):

    ASSET = "asset", _("Asset Charts")
    TRANSFER = "transfer", _("Asset Transfer Charts")
    WORKFLOW = "workflow", _("Workflow Charts")  
    DISPOSAL = "disposal", _("Asset Disposal Charts")
    AUDIT = "audit", _("Audit Breakdown Charts")
    ACTIVITY = "activity", _("Activity Charts")
    TOTAL_COST_BREAKDOWN = "total-cost-breakdown", _("Total Cost Breakdown Charts") # used kebab-case becoz it is used in URLs


class UserDashboardPreferences(models.Model):
    """
    Model for storing user dashboard preferences.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="user_dashboard_preferences",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="dashboard_preferences",
        verbose_name=_("User"),
    )
    layout_type = models.CharField(
        _("Layout Type"),
        max_length=50,
        default="grid",
        choices=[
            ("grid", _("Grid")),
            ("list", _("List")),
        ],
    )
    visible_charts = models.JSONField(
        _("Visible Charts"),
        default=list,
        help_text=_("List of chart types that are visible to the user"),
    )
    refresh_interval = models.IntegerField(
        _("Refresh Interval"),
        default=300,
        help_text=_("Auto-refresh interval in seconds"),
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Dashboard Preference")
        verbose_name_plural = _("User Dashboard Preferences")
        ordering = ["user__email"]
        indexes = [
            models.Index(fields=["user"], name="idx_dashboard_user"),
            models.Index(fields=["company"], name="idx_dashboard_company"),
            models.Index(fields=["user", "company"], name="idx_dashboard_user_company"),
        ]

        # Add unique constraint for user + company
        unique_together = [["user", "company"]] # Not needed due to OneToOneField

    def __str__(self):
        return f"Dashboard preferences for {self.user}"


class DashboardChartConfig(models.Model):
    """
    Model for dashboard chart configuration.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="dashboard_chart_configs",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    chart_type = models.CharField(
        _("Chart Type"),
        max_length=50,
        help_text=_("Unique identifier for the chart type"),
    )
    display_name = models.CharField(
        _("Display Name"),
        max_length=100,
        help_text=_("User-friendly name for the chart"),
    )
    description = models.TextField(
        _("Description"),
        blank=True,
        null=True,
        help_text=_("Description of what the chart displays"),
    )
    required_permission = models.CharField(
        _("Required Permission"),
        max_length=100,
        help_text=_("Permission required to view this chart"),
    )
    default_visible = models.BooleanField(
        _("Default Visible"),
        default=True,
        help_text=_("Whether the chart is visible by default"),
    )
    chart_order = models.IntegerField(
        _("Chart Order"),
        default=0,
        help_text=_("Order in which the chart appears"),
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_chart_configs",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_chart_configs",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Dashboard Chart Configuration")
        verbose_name_plural = _("Dashboard Chart Configurations")
        ordering = ["chart_order", "display_name"]
        indexes = [
            models.Index(fields=["chart_type"], name="idx_chart_type"),
            models.Index(fields=["required_permission"], name="idx_chart_permission"),
            models.Index(fields=["default_visible"], name="idx_chart_visible"),
            models.Index(fields=["company"], name="idx_chart_company"),
            models.Index(fields=["chart_type", "company"], name="idx_chart_type_company"),
        ]

        # Add unique constraint for company + chart_type
        unique_together = [["company", "chart_type"]]

    def __str__(self):
        return f"{self.display_name} ({self.chart_type})"
