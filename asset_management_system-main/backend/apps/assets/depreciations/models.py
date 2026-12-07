from decimal import Decimal
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.db.models import UniqueConstraint
from django.db.models.functions import TruncDate
from apps.core.managers import CompanyManager

User = get_user_model()

class NBVHistory(models.Model):
    """
    Model for tracking Net Book Value history for audit purposes.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="nbv_history",
        verbose_name=_("Asset"),
    )
    calculation_date = models.DateTimeField(_("Calculation Date"))
    as_of_date = models.DateField(_("As Of Date"))
    asset_cost = models.DecimalField(_("Asset Cost"), max_digits=15, decimal_places=2)
    total_depreciation = models.DecimalField(_("Total Depreciation"), max_digits=15, decimal_places=2)
    residual_value = models.DecimalField(_("Residual Value"), max_digits=15, decimal_places=2, default=0)
    residual_value_reached = models.BooleanField(_("Residual Value Reached"), default=False)
    net_book_value = models.DecimalField(_("Net Book Value"), max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_nbv_history",
        blank=True,
        null=True,
        verbose_name=_("Created By"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("NBV History")
        verbose_name_plural = _("NBV History")
        ordering = ["-calculation_date"]
        indexes = [
            models.Index(fields=["asset"], name="idx_nbv_hist_asset"),
            models.Index(fields=["calculation_date"], name="idx_nbv_hist_calc_date"),
            models.Index(fields=["as_of_date"], name="idx_nbv_hist_as_of_date"),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - NBV Calculation on {self.calculation_date}"


class DepreciationParametersHistory(models.Model):
    """
    Model for tracking changes to asset depreciation parameters.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="depreciation_parameters_history",
        verbose_name=_("Asset"),
    )
    
    # Current values
    depreciation_rate = models.DecimalField(
        _("Depreciation Rate (%)"), max_digits=5, decimal_places=2, blank=True, null=True
    )
    depreciation_start_date = models.DateField(
        _("Depreciation Start Date"), blank=True, null=True
    )
    expected_end_date = models.DateField(
        _("Expected End Date"), blank=True, null=True
    )
    residual_value = models.DecimalField(
        _("Residual Value"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    accumulated_depreciation_opening_balance = models.DecimalField(
        _("Accumulated Depreciation Opening Balance"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    
    # Previous values
    previous_depreciation_rate = models.DecimalField(
        _("Previous Depreciation Rate (%)"), max_digits=5, decimal_places=2, blank=True, null=True
    )
    previous_depreciation_start_date = models.DateField(
        _("Previous Depreciation Start Date"), blank=True, null=True
    )
    previous_expected_end_date = models.DateField(
        _("Previous Expected End Date"), blank=True, null=True
    )
    previous_residual_value = models.DecimalField(
        _("Previous Residual Value"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    previous_accumulated_depreciation_opening_balance = models.DecimalField(
        _("Previous Accumulated Depreciation Opening Balance"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    
    change_reason = models.TextField(_("Change Reason"), blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_depreciation_parameters_history",
        blank=True,
        null=True,
        verbose_name=_("Created By"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Depreciation Parameters History")
        verbose_name_plural = _("Depreciation Parameters History")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["asset"], name="idx_depr_param_hist_asset"),
            models.Index(fields=["created_at"], name="idx_depr_param_hist_created"),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Depreciation Parameters Change at {self.created_at}"


class DepreciationCalculation(models.Model):
    """
    Model for storing depreciation calculation results.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="depreciation_calculations",
        verbose_name=_("Asset"),
    )
    calculation_date = models.DateField(_("Calculation Date"))
    asset_cost = models.DecimalField(_("Asset Cost"), max_digits=15, decimal_places=2)
    residual_value = models.DecimalField(_("Residual Value"), max_digits=15, decimal_places=2)
    depreciable_amount = models.DecimalField(_("Depreciable Amount"), max_digits=15, decimal_places=2)
    depreciation_rate = models.DecimalField(_("Depreciation Rate (%)"), max_digits=5, decimal_places=2)
    annual_depreciation = models.DecimalField(_("Annual Depreciation"), max_digits=15, decimal_places=2, blank=True, null=True)
    daily_depreciation = models.DecimalField(_("Daily Depreciation"), max_digits=15, decimal_places=2, blank=True, null=True)
    elapsed_days = models.IntegerField(_("Elapsed Days"), blank=True, null=True)
    period_depreciation = models.DecimalField(_("Period Depreciation"), max_digits=15, decimal_places=2, blank=True, null=True)
    accumulated_depreciation = models.DecimalField(_("Accumulated Depreciation"), max_digits=15, decimal_places=2, blank=True, null=True)
    net_book_value = models.DecimalField(_("Net Book Value"), max_digits=15, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_depreciation_calculations",
        blank=True,
        null=True,
        verbose_name=_("Created By"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Depreciation Calculation")
        verbose_name_plural = _("Depreciation Calculations")
        ordering = ["-calculation_date"]
        indexes = [
            models.Index(fields=["asset"], name="idx_depr_calc_asset"),
            models.Index(fields=["calculation_date"], name="idx_depr_calc_date"),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Depreciation Calculation on {self.calculation_date}"


class DepreciationDashboardAnalytics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("company.Company",on_delete=models.CASCADE,related_name="dashboard_snapshots",blank=True,null=True)
    reported_datetime = models.DateTimeField()
    total_assets = models.PositiveIntegerField(default=0)
    active_assets = models.PositiveIntegerField(default=0)
    depreciated_assets = models.PositiveIntegerField(default=0)

    total_nbv = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    total_accumulated_depreciation = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))

    monthly_depreciation_trend = models.JSONField(default=dict, blank=True)
    depreciation_by_category = models.JSONField(default=dict, blank=True)
    depreciation_by_location = models.JSONField(default=dict, blank=True)
    nbv_distribution = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_depreciation_dashboard_analytics",
        blank=True,
        null=True,
    )
    objects = CompanyManager()
    class Meta:
        verbose_name = _("Depreciation Dashboard Analytics")
        verbose_name_plural = _("Depreciation Dashboard Analytics")
        ordering = ["-reported_datetime"]
        indexes = [
            models.Index(fields=["company"], name="idx_dep_dash_comp"),
            models.Index(fields=["reported_datetime"], name="idx_dep_dash_reported"),
        ]
        constraints = [
            UniqueConstraint(TruncDate("reported_datetime"), "company", name="unique_dep_dashboard_company_date"),
        ]

    def __str__(self):
        return f"Depreciation Dashboard Analytics for {self.company.name} at {self.reported_datetime}"


