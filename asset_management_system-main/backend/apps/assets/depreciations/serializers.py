"""
Serializers for the depreciation module.
"""

from rest_framework import serializers
from decimal import Decimal
from datetime import date
from django.utils.translation import gettext_lazy as _

from apps.assets.models import Asset
from apps.assets.depreciations.models import (
    DepreciationDashboardAnalytics,
    # DepreciationSchedule,
)
from apps.company.models import Company


class DepreciationDashboardAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for daily depreciation dashboard snapshots.

    Use this to create and retrieve daily snapshots for a company. JSON fields are
    validated as JSON structures by DRF's JSONField.
    """

    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all())
    monthly_depreciation_trend = serializers.JSONField(required=False, allow_null=True)
    depreciation_by_category = serializers.JSONField(required=False, allow_null=True)
    depreciation_by_location = serializers.JSONField(required=False, allow_null=True)
    nbv_distribution = serializers.JSONField(required=False, allow_null=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True, default=serializers.CurrentUserDefault())

    class Meta:
        model = DepreciationDashboardAnalytics
        fields = [
            "id",
            "company",
            "reported_datetime",
            "total_assets",
            "active_assets",
            "depreciated_assets",
            "total_nbv",
            "total_accumulated_depreciation",
            "monthly_depreciation_trend",
            "depreciation_by_category",
            "depreciation_by_location",
            "nbv_distribution",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by"]

    def create(self, validated_data):
        request = self.context.get("request") if hasattr(self, "context") else None
        user = getattr(request, "user", None)
        if user and not validated_data.get("created_by"):
            validated_data["created_by"] = user
        return super().create(validated_data)
    
    def validate_monthly_depreciation_trend(self, value):
        # Expect a mapping of period->number
        if value is None:
            return value
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("monthly_depreciation_trend must be an object mapping period->value"))
        for k, v in value.items():
            try:
                # ensure numeric
                Decimal(str(v))
            except Exception:
                raise serializers.ValidationError(_("monthly_depreciation_trend values must be numeric"))
        return value

    def validate_depreciation_by_category(self, value):
        if value is None:
            return value
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("depreciation_by_category must be an object mapping category->value"))
        return value

    def validate_depreciation_by_location(self, value):
        if value is None:
            return value
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("depreciation_by_location must be an object mapping location->value"))
        return value

    def validate(self, data):
        # basic numeric checks
        total_assets = data.get("total_assets")
        active_assets = data.get("active_assets")
        depreciated_assets = data.get("depreciated_assets")
        if total_assets is not None:
            if total_assets < 0:
                raise serializers.ValidationError({"total_assets": _("total_assets must be >= 0")})
            if active_assets is not None and active_assets > total_assets:
                raise serializers.ValidationError({"active_assets": _("active_assets cannot exceed total_assets")})
            if depreciated_assets is not None and depreciated_assets > total_assets:
                raise serializers.ValidationError({"depreciated_assets": _("depreciated_assets cannot exceed total_assets")})

        # ensure only one snapshot per company per day
        company = data.get("company")
        reported_dt = data.get("reported_datetime")
        if company and reported_dt:
            qs = DepreciationDashboardAnalytics.objects.filter(company=company, reported_datetime__date=reported_dt.date())
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(_("A snapshot for this company and date already exists"))

        return data


class DepreciationSchedulePointSerializer(serializers.Serializer):
    """
    Serializer for depreciation schedule point.
    """
    periodEndDate = serializers.DateField()
    periodDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    accumulatedDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    netBookValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    residualValueReached = serializers.BooleanField()


class DepreciationScheduleAssetSerializer(serializers.Serializer):
    """
    Serializer for asset in depreciation schedule report.
    """
    assetId = serializers.CharField()
    assetName = serializers.CharField()
    assetCategory = serializers.CharField(allow_null=True)
    assetCost = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    residualValue = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    depreciationRate = serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True)
    depreciationStartDate = serializers.DateField(allow_null=True)
    expectedEndDate = serializers.DateField(allow_null=True)
    accumulatedDepreciationToDate = serializers.DecimalField(max_digits=15, decimal_places=2)
    netBookValueToDate = serializers.DecimalField(max_digits=15, decimal_places=2)
    schedulePoints = DepreciationSchedulePointSerializer(many=True)


class DepreciationSchedulePeriodTotalSerializer(serializers.Serializer):
    """
    Serializer for period total in depreciation schedule report.
    """
    periodEndDate = serializers.DateField()
    totalPeriodDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalAccumulatedDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalNetBookValue = serializers.DecimalField(max_digits=15, decimal_places=2)


class DepreciationScheduleSummarySerializer(serializers.Serializer):
    """
    Serializer for depreciation schedule report summary.
    """
    totalAssets = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalResidualValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalAccumulatedDepreciationToDate = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalNetBookValueToDate = serializers.DecimalField(max_digits=15, decimal_places=2)
    periodTotals = DepreciationSchedulePeriodTotalSerializer(many=True)


class AccumulatedDepreciationAssetSerializer(serializers.Serializer):
    """
    Serializer for asset in accumulated depreciation report.
    """
    assetId = serializers.CharField()
    assetName = serializers.CharField()
    assetCategory = serializers.CharField(allow_null=True)
    department = serializers.CharField(allow_null=True)
    location = serializers.CharField(allow_null=True)
    acquisitionDate = serializers.DateField(allow_null=True)
    assetCost = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    residualValue = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    depreciationStartDate = serializers.DateField(allow_null=True)
    expectedEndDate = serializers.DateField(allow_null=True)
    accumulatedDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    netBookValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    depreciationPercentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    fullyDepreciated = serializers.BooleanField()


class AccumulatedDepreciationGroupingSerializer(serializers.Serializer):
    """
    Serializer for grouping in accumulated depreciation report.
    """
    groupName = serializers.CharField()
    groupValue = serializers.CharField(allow_null=True)
    assetCount = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalResidualValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalAccumulatedDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalNetBookValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    averageDepreciationPercentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class AccumulatedDepreciationSummarySerializer(serializers.Serializer):
    """
    Serializer for accumulated depreciation report summary.
    """
    totalAssets = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalResidualValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalAccumulatedDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalNetBookValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    overallDepreciationPercentage = serializers.DecimalField(max_digits=5, decimal_places=2)


# New serializers for US-DEP-RA-03: Depreciation Analytics Dashboard

class DepreciationTrendPointSerializer(serializers.Serializer):
    """
    Serializer for a point in a depreciation trend chart.
    """
    period = serializers.CharField()
    value = serializers.DecimalField(max_digits=15, decimal_places=2)


class DepreciationDistributionItemSerializer(serializers.Serializer):
    """
    Serializer for an item in a depreciation distribution chart.
    """
    label = serializers.CharField()
    value = serializers.DecimalField(max_digits=15, decimal_places=2)
    count = serializers.IntegerField()
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class ApproachingFullDepreciationItemSerializer(serializers.Serializer):
    """
    Serializer for an asset approaching full depreciation.
    """
    assetId = serializers.CharField()
    assetName = serializers.CharField()
    assetCategory = serializers.CharField(allow_null=True)
    department = serializers.CharField(allow_null=True)
    expectedEndDate = serializers.DateField()
    remainingValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    remainingPercentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class NBVPercentageItemSerializer(serializers.Serializer):
    """
    Serializer for NBV percentage distribution.
    """
    range = serializers.CharField()
    count = serializers.IntegerField()
    totalValue = serializers.DecimalField(max_digits=15, decimal_places=2)
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class ActualVsProjectedItemSerializer(serializers.Serializer):
    """
    Serializer for actual vs projected depreciation comparison.
    """
    period = serializers.CharField()
    actual = serializers.DecimalField(max_digits=15, decimal_places=2)
    projected = serializers.DecimalField(max_digits=15, decimal_places=2)
    variance = serializers.DecimalField(max_digits=15, decimal_places=2)
    variancePercentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class DepreciationAnalyticsDashboardSerializer(serializers.Serializer):
    """
    Serializer for depreciation analytics dashboard.
    """
    dashboardId = serializers.CharField()
    dashboardName = serializers.CharField()
    timePeriod = serializers.DictField()
    generatedAt = serializers.DateTimeField()
    
    monthlyExpenseTrend = DepreciationTrendPointSerializer(many=True, required=False)
    quarterlyExpenseTrend = DepreciationTrendPointSerializer(many=True, required=False)
    yearlyExpenseTrend = DepreciationTrendPointSerializer(many=True, required=False)
    
    byCategory = DepreciationDistributionItemSerializer(many=True, required=False)
    byDepartment = DepreciationDistributionItemSerializer(many=True, required=False)
    byLocation = DepreciationDistributionItemSerializer(many=True, required=False)
    
    approachingFullDepreciation = ApproachingFullDepreciationItemSerializer(many=True, required=False)
    nbvPercentageDistribution = NBVPercentageItemSerializer(many=True, required=False)
    actualVsProjected = ActualVsProjectedItemSerializer(many=True, required=False)
    
    summary = serializers.DictField()


# New serializers for US-DEP-RA-04: Financial Impact Analysis

class ImpactAnalysisPointSerializer(serializers.Serializer):
    """
    Serializer for a point in the impact analysis.
    """
    periodEndDate = serializers.DateField()
    currentDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    alternativeDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    difference = serializers.DecimalField(max_digits=15, decimal_places=2)
    percentageChange = serializers.DecimalField(max_digits=5, decimal_places=2)


class ImpactAnalysisAssetSerializer(serializers.Serializer):
    """
    Serializer for asset in impact analysis.
    """
    assetId = serializers.CharField()
    assetName = serializers.CharField()
    assetCategory = serializers.CharField(allow_null=True)
    assetCost = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    
    currentParameters = serializers.DictField()
    alternativeParameters = serializers.DictField()
    
    currentTotalDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    alternativeTotalDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalDifference = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalPercentageChange = serializers.DecimalField(max_digits=5, decimal_places=2)
    
    impactPoints = ImpactAnalysisPointSerializer(many=True)


class ImpactAnalysisPeriodTotalSerializer(serializers.Serializer):
    """
    Serializer for period total in impact analysis.
    """
    periodEndDate = serializers.DateField()
    totalCurrentDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalAlternativeDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalDifference = serializers.DecimalField(max_digits=15, decimal_places=2)
    averagePercentageChange = serializers.DecimalField(max_digits=5, decimal_places=2)


class ImpactAnalysisSummarySerializer(serializers.Serializer):
    """
    Serializer for impact analysis summary.
    """
    totalAssets = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    
    currentTotalDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    alternativeTotalDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalDifference = serializers.DecimalField(max_digits=15, decimal_places=2)
    overallPercentageChange = serializers.DecimalField(max_digits=5, decimal_places=2)
    
    periodTotals = ImpactAnalysisPeriodTotalSerializer(many=True)


# New serializers for US-DEP-RA-05: Depreciation Forecast Report

class PlannedAcquisitionSerializer(serializers.Serializer):
    """
    Serializer for a planned acquisition in the forecast report.
    """
    name = serializers.CharField()
    category = serializers.CharField(allow_null=True)
    department = serializers.CharField(allow_null=True)
    location = serializers.CharField(allow_null=True)
    acquisitionDate = serializers.DateField()
    cost = serializers.DecimalField(max_digits=15, decimal_places=2)
    residualValue = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    depreciationRate = serializers.DecimalField(max_digits=5, decimal_places=2)
    usefulLifeYears = serializers.IntegerField(allow_null=True)


class ForecastPeriodSerializer(serializers.Serializer):
    """
    Serializer for a forecast period.
    """
    periodEndDate = serializers.DateField()
    existingAssetsDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    plannedAcquisitionsDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    totalDepreciation = serializers.DecimalField(max_digits=15, decimal_places=2)
    confidenceLowerBound = serializers.DecimalField(max_digits=15, decimal_places=2, required=False)
    confidenceUpperBound = serializers.DecimalField(max_digits=15, decimal_places=2, required=False)


class ForecastAssetSerializer(serializers.Serializer):
    """
    Serializer for an asset in the forecast report.
    """
    assetId = serializers.CharField()
    assetName = serializers.CharField()
    assetCategory = serializers.CharField(allow_null=True)
    department = serializers.CharField(allow_null=True)
    location = serializers.CharField(allow_null=True)
    acquisitionDate = serializers.DateField(allow_null=True)
    assetCost = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    residualValue = serializers.DecimalField(max_digits=15, decimal_places=2, allow_null=True)
    depreciationRate = serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True)
    usefulLifeYears = serializers.IntegerField(allow_null=True)
    isPlannedAcquisition = serializers.BooleanField()
    forecastPeriods = ForecastPeriodSerializer(many=True)


class ForecastGroupingSerializer(serializers.Serializer):
    """
    Serializer for a grouping in the forecast report.
    """
    groupName = serializers.CharField()
    groupValue = serializers.CharField(allow_null=True)
    assetCount = serializers.IntegerField()
    existingAssetsCount = serializers.IntegerField()
    plannedAcquisitionsCount = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    forecastPeriods = ForecastPeriodSerializer(many=True)


class ForecastSummarySerializer(serializers.Serializer):
    """
    Serializer for the forecast report summary.
    """
    totalAssets = serializers.IntegerField()
    existingAssetsCount = serializers.IntegerField()
    plannedAcquisitionsCount = serializers.IntegerField()
    totalAssetCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    existingAssetsCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    plannedAcquisitionsCost = serializers.DecimalField(max_digits=15, decimal_places=2)
    forecastPeriods = ForecastPeriodSerializer(many=True)
    confidenceInterval = serializers.IntegerField(required=False)


# Serializers for Asset Parameters Management API endpoints

class AssetDepreciationParametersUpdateSerializer(serializers.Serializer):
    """
    Serializer for updating asset depreciation parameters.
    """
    depreciationRate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        help_text=_("Depreciation rate percentage (0-100)")
    )
    depreciationStartDate = serializers.DateField(
        required=False,
        help_text=_("Date when depreciation starts")
    )
    expectedEndDate = serializers.DateField(
        required=False,
        help_text=_("Expected end date for depreciation")
    )
    residualValue = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        required=False,
        help_text=_("Residual value of the asset")
    )
    accumulatedDepreciationOpeningBalance = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        required=False,
        help_text=_("Opening balance for accumulated depreciation")
    )
    changeReason = serializers.CharField(
        max_length=500,
        required=False,
        help_text=_("Reason for the parameter change")
    )
    
    def validate_depreciationRate(self, value):
        """Validate depreciation rate is between 0 and 100."""
        if value is not None and (value < 0 or value > 100):
            raise serializers.ValidationError(
                _("Depreciation rate must be between 0 and 100")
            )
        return value
    
    def validate_residualValue(self, value):
        """Validate residual value is not negative."""
        if value is not None and value < 0:
            raise serializers.ValidationError(
                _("Residual value cannot be negative")
            )
        return value
    
    def validate(self, data):
        """Cross-field validation."""
        start_date = data.get('depreciationStartDate')
        end_date = data.get('expectedEndDate')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError(
                _("Expected end date must be after depreciation start date")
            )
        
        return data


class BulkDepreciationParametersUpdateSerializer(serializers.Serializer):
    """
    Serializer for bulk updating asset depreciation parameters.
    """
    assetIds = serializers.ListField(
        child=serializers.UUIDField(),
        help_text=_("List of asset IDs to update")
    )
    parameters = serializers.DictField(
        help_text=_("Parameters to update for all assets"),
        child=serializers.CharField()
    )
    changeReason = serializers.CharField(
        max_length=500,
        required=False,
        help_text=_("Reason for the bulk parameter change")
    )
    
    def validate_assetIds(self, value):
        """Validate that asset IDs list is not empty."""
        if not value:
            raise serializers.ValidationError(
                _("Asset IDs list cannot be empty")
            )
        return value
    
    def validate_parameters(self, value):
        """Validate parameters dictionary."""
        if not value:
            raise serializers.ValidationError(
                _("Parameters dictionary cannot be empty")
            )
        
        # Validate individual parameter values if present
        if 'depreciationRate' in value:
            try:
                rate = Decimal(str(value['depreciationRate']))
                if rate < 0 or rate > 100:
                    raise serializers.ValidationError(
                        _("Depreciation rate must be between 0 and 100")
                    )
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    _("Invalid depreciation rate format")
                )
            
        if 'residualValue' in value:
            try:
                residual = Decimal(str(value['residualValue']))
                if residual < 0:
                    raise serializers.ValidationError(
                        _("Residual value cannot be negative")
                    )
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    _("Invalid residual value format")
                )
        
        return value


class AssetDepreciationListSerializer(serializers.ModelSerializer):
    """
    Compact serializer for asset depreciation listing.
    """
    asset_category_detail = serializers.SerializerMethodField()
    financial_info_detail = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "asset_category",
            "asset_category_detail",
            "purchase_value",
            "current_value",
            "financial_info_detail",
        ]

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_financial_info_detail(self, obj):
        financial_info = getattr(obj, 'financial_info', None)
        if financial_info:
            return {
                "depreciation_rate": financial_info.depreciation_rate,
            }
        return None


# class DepreciationScheduleCreateSerializer(serializers.ModelSerializer):
#     """Serializer ONLY for creating DepreciationSchedule entries via POST."""
    
#     asset_id = serializers.UUIDField(write_only=True)
#     company_id = serializers.UUIDField(write_only=True)
    
#     class Meta:
#         model = DepreciationSchedule
#         fields = [
#             'company_id', 'asset_id', 'period_end_date', 
#             'period_depreciation', 'accumulated_depreciation', 
#             'net_book_value', 'residual_value_reached'
#         ]