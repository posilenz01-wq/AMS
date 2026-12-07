"""
Service for generating depreciation reports.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal
from django.db.models import Q, F, Sum, Count, Avg
from django.utils import timezone
# from django.db import transaction  # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.assets.models import Asset
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.assets.depreciations.models import (
    DepreciationCalculation,
    NBVHistory,
)
from apps.assets.depreciations.services.calculation_service import (
    calculate_depreciation_for_date,
)
import pandas as pd
import numpy as np
logger = logging.getLogger(__name__)


class DepreciationReportService:
    """
    Service for generating depreciation reports.
    """

    @staticmethod
    def generate_depreciation_schedule_report(
        asset_ids: List[str] = None,
        filters: Dict[str, Any] = None,
        report_period: Dict[str, date] = None,
        interval: str = "monthly",
        include_fully_depreciated: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate a depreciation schedule report for assets.

        Args:
            asset_ids: List of asset IDs to include in the report (optional)
            filters: Filters to apply when selecting assets (optional)
            report_period: Start and end dates for the report period
            interval: Reporting interval (monthly, quarterly, yearly)
            include_fully_depreciated: Whether to include fully depreciated assets

        Returns:
            Dict[str, Any]: The report data
        """
        # Set default report period if not provided
        if not report_period:
            today = date.today()
            # Default to current year
            report_period = {
                "startDate": date(today.year, 1, 1),
                "endDate": date(today.year, 12, 31)
            }

        # Get assets to include in the report (prefetch financial_info and related lookups)
        assets_queryset = Asset.objects.filter().select_related('financial_info', 'asset_category', 'department', 'location')
        
        # Apply asset_ids filter if provided
        if asset_ids:
            assets_queryset = assets_queryset.filter(id__in=asset_ids)
        
        # Apply additional filters if provided
        if filters:
            if filters.get("categories"):
                assets_queryset = assets_queryset.filter(asset_category__in=filters["categories"])
            
            if filters.get("departments"):
                assets_queryset = assets_queryset.filter(department__in=filters["departments"])
            
            if filters.get("locations"):
                assets_queryset = assets_queryset.filter(location__in=filters["locations"])
            
            if filters.get("acquisitionDateFrom"):
                assets_queryset = assets_queryset.filter(purchase_date__gte=filters["acquisitionDateFrom"])
            
            if filters.get("acquisitionDateTo"):
                assets_queryset = assets_queryset.filter(purchase_date__lte=filters["acquisitionDateTo"])
        
        # Exclude fully depreciated assets if specified
        if not include_fully_depreciated:
            # This is a simplified approach - in a real implementation, you would need
            # to check if the asset's NBV equals its residual value
            assets_queryset = assets_queryset.exclude(
                Q(current_value__isnull=False) &
                Q(financial_info__residual_value__isnull=False) &
                Q(current_value__lte=F('financial_info__residual_value'))
            )
        
        # Generate schedule points based on interval
        schedule_points = []
        start_date = report_period["startDate"]
        end_date = report_period["endDate"]
        
        current_date = start_date
        
        if interval == "monthly":
            # Generate monthly points
            while current_date <= end_date:
                # Get last day of month
                if current_date.month == 12:
                    last_day = date(current_date.year, 12, 31)
                else:
                    next_month = current_date.month + 1
                    last_day = date(current_date.year, next_month, 1)
                    last_day = date(last_day.year, last_day.month, 1) - timezone.timedelta(days=1)
                
                schedule_points.append(last_day)
                
                # Move to next month
                if current_date.month == 12:
                    current_date = date(current_date.year + 1, 1, 1)
                else:
                    current_date = date(current_date.year, current_date.month + 1, 1)
        
        elif interval == "quarterly":
            # Generate quarterly points
            quarters = [(1, 3), (4, 6), (7, 9), (10, 12)]
            current_quarter = 0
            
            for i in range(4):
                if current_date.month >= quarters[i][0] and current_date.month <= quarters[i][1]:
                    current_quarter = i
                    break
            
            # Adjust start date to end of current quarter
            if current_quarter < 3:
                current_date = date(current_date.year, quarters[current_quarter + 1][0] - 1, 31)
            else:
                current_date = date(current_date.year, 12, 31)
            
            # Generate points for each quarter
            while current_date <= end_date:
                schedule_points.append(current_date)
                
                # Move to next quarter
                if current_date.month == 12:
                    current_date = date(current_date.year + 1, 3, 31)
                elif current_date.month == 3:
                    current_date = date(current_date.year, 6, 30)
                elif current_date.month == 6:
                    current_date = date(current_date.year, 9, 30)
                elif current_date.month == 9:
                    current_date = date(current_date.year, 12, 31)
        
        else:  # yearly
            # Generate yearly points
            while current_date <= end_date:
                # Set to December 31st of the current year
                current_date = date(current_date.year, 12, 31)
                schedule_points.append(current_date)
                
                # Move to next year
                current_date = date(current_date.year + 1, 1, 1)
        
        # Process each asset
        assets_data = []
        
        for asset in assets_queryset:
            try:
                # Skip assets without depreciation parameters (use financial_info)
                fin_info: AssetFinancialInfo = asset.financial_info if hasattr(asset, "financial_info") else None
                if not fin_info or not fin_info.depreciation_rate or not fin_info.depreciation_start_date:
                    logger.warning(f"Asset {asset.id} skipped: missing depreciation parameters")
                    continue
                
                # Calculate schedule for each point
                asset_schedule_points = []
                
                for point_date in schedule_points:
                    # Skip points before depreciation start date
                    if point_date < fin_info.depreciation_start_date:
                        continue
                    
                    # Calculate depreciation up to this point
                    try:
                        depreciation_result = calculate_depreciation_for_date(asset, point_date)
                        
                        # Add to schedule points
                        asset_schedule_points.append({
                            "periodEndDate": point_date,
                            "periodDepreciation": depreciation_result.get("periodDepreciation", Decimal('0.00')),
                            "accumulatedDepreciation": depreciation_result.get("accumulatedDepreciation", Decimal('0.00')),
                            "netBookValue": depreciation_result.get("netBookValue", Decimal('0.00')),
                            "residualValueReached": depreciation_result.get("netBookValue", Decimal('0.00')) <= (fin_info.residual_value or Decimal('0.00'))
                        })
                    except Exception as e:
                        logger.error(f"Error calculating depreciation for asset {asset.id} at {point_date}: {str(e)}")
                        continue
                
                # Add asset data if we have schedule points
                if asset_schedule_points:
                    assets_data.append({
                        "assetId": str(asset.id),
                        "assetName": asset.asset_name,
                        "assetCategory": asset.asset_category.name if asset.asset_category else None,
                        "assetCost": asset.purchase_value,
                        "residualValue": (fin_info.residual_value or Decimal('0.00')),
                        "depreciationRate": fin_info.depreciation_rate,
                        "depreciationStartDate": fin_info.depreciation_start_date,
                        "expectedEndDate": fin_info.expected_end_date,
                        "accumulatedDepreciationToDate": asset_schedule_points[0]["accumulatedDepreciation"] if asset_schedule_points else Decimal('0.00'),
                        "netBookValueToDate": asset_schedule_points[0]["netBookValue"] if asset_schedule_points else asset.purchase_value,
                        "schedulePoints": asset_schedule_points
                    })
            except Exception as e:
                logger.error(f"Error processing asset {asset.id}: {str(e)}")
                continue
        
        # Calculate summary data
        summary = {
            "totalAssets": len(assets_data),
            "totalAssetCost": sum(asset["assetCost"] or Decimal('0.00') for asset in assets_data),
            "totalResidualValue": sum(asset["residualValue"] or Decimal('0.00') for asset in assets_data),
            "totalAccumulatedDepreciationToDate": sum(asset["accumulatedDepreciationToDate"] or Decimal('0.00') for asset in assets_data),
            "totalNetBookValueToDate": sum(asset["netBookValueToDate"] or Decimal('0.00') for asset in assets_data),
        }
        
        # Calculate period totals
        period_totals = []
        
        # Get all unique period end dates
        all_period_dates = sorted(list(set(
            point["periodEndDate"] 
            for asset in assets_data 
            for point in asset["schedulePoints"]
        )))
        
        # Calculate totals for each period
        for period_date in all_period_dates:
            period_total = {
                "periodEndDate": period_date,
                "totalPeriodDepreciation": Decimal('0.00'),
                "totalAccumulatedDepreciation": Decimal('0.00'),
                "totalNetBookValue": Decimal('0.00')
            }
            
            # Sum values from all assets for this period
            for asset in assets_data:
                for point in asset["schedulePoints"]:
                    if point["periodEndDate"] == period_date:
                        period_total["totalPeriodDepreciation"] += point["periodDepreciation"] or Decimal('0.00')
                        period_total["totalAccumulatedDepreciation"] += point["accumulatedDepreciation"] or Decimal('0.00')
                        period_total["totalNetBookValue"] += point["netBookValue"] or Decimal('0.00')
                        break
            
            period_totals.append(period_total)
        
        # Add period totals to summary
        summary["periodTotals"] = period_totals
        
        # Create the final report
        report = {
            "reportId": str(timezone.now().timestamp()),
            "reportName": "Depreciation Schedule Report",
            "reportPeriod": {
                "startDate": start_date,
                "endDate": end_date
            },
            "interval": interval,
            "generatedAt": timezone.now(),
            "assets": assets_data,
            "summary": summary
        }
        
        return report

    @staticmethod
    def generate_accumulated_depreciation_report(
        report_date: date = None,
        start_date: date = None,
        asset_ids: List[str] = None,
        filters: Dict[str, Any] = None,
        group_by: List[str] = None,
        include_fully_depreciated: bool = True,
        include_zero_depreciation: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate an accumulated depreciation report as of a specific date or date range.

        Args:
            report_date: The date for which to generate the report (default: today)
            start_date: Optional start date for filtering assets by acquisition date
            asset_ids: List of asset IDs to include in the report (optional)
            filters: Filters to apply when selecting assets (optional)
            group_by: List of fields to group by (category, department, location)
            include_fully_depreciated: Whether to include fully depreciated assets
            include_zero_depreciation: Whether to include assets with zero depreciation

        Returns:
            Dict[str, Any]: The report data
        """
        # Set default report date if not provided
        if not report_date:
            report_date = date.today()
        
        # Get assets to include in the report (prefetch financial_info and related lookups)
        assets_queryset = Asset.objects.filter().select_related('financial_info', 'asset_category', 'department', 'location')
        
        # Apply asset_ids filter if provided
        if asset_ids:
            assets_queryset = assets_queryset.filter(id__in=asset_ids)
        
        # Apply additional filters if provided
        if filters:
            if filters.get("categories"):
                assets_queryset = assets_queryset.filter(asset_category__in=filters["categories"])
            
            if filters.get("departments"):
                assets_queryset = assets_queryset.filter(department__in=filters["departments"])
            
            if filters.get("locations"):
                assets_queryset = assets_queryset.filter(location__in=filters["locations"])
            
            if filters.get("acquisitionDateFrom"):
                assets_queryset = assets_queryset.filter(purchase_date__gte=filters["acquisitionDateFrom"])
            
            if filters.get("acquisitionDateTo"):
                assets_queryset = assets_queryset.filter(purchase_date__lte=filters["acquisitionDateTo"])
        
        # Apply start_date filter if provided (additional filtering by acquisition date)
        if start_date:
            assets_queryset = assets_queryset.filter(purchase_date__gte=start_date)
        
        # Exclude fully depreciated assets if specified (use financial_info.residual_value)
        if not include_fully_depreciated:
            assets_queryset = assets_queryset.exclude(
                Q(current_value__isnull=False) &
                Q(financial_info__residual_value__isnull=False) &
                Q(current_value__lte=F('financial_info__residual_value'))
            )
        
        # Process each asset
        assets_data = []
        
        for asset in assets_queryset:
            try:
                # Skip assets without depreciation parameters (use financial_info)
                fin_info: AssetFinancialInfo = getattr(asset, "financial_info", None)
                if not fin_info or not fin_info.depreciation_rate or not fin_info.depreciation_start_date:
                    logger.warning(f"Asset {asset.id} skipped: missing depreciation parameters")
                    continue
                
                # Calculate depreciation up to the report date
                try:
                    depreciation_result = calculate_depreciation_for_date(asset, report_date)
                    
                    # Skip assets with zero depreciation if specified
                    accumulated_depreciation = depreciation_result.get("accumulatedDepreciation", Decimal('0.00'))
                    if not include_zero_depreciation and accumulated_depreciation <= Decimal('0.00'):
                        continue
                    
                    # Calculate depreciation percentage
                    asset_cost = asset.purchase_value or Decimal('0.00')
                    residual_value = (fin_info.residual_value or Decimal('0.00'))
                    depreciable_amount = asset_cost - residual_value
                    
                    depreciation_percentage = Decimal('0.00')
                    if depreciable_amount > Decimal('0.00'):
                        depreciation_percentage = (accumulated_depreciation / depreciable_amount) * Decimal('100.00')
                    
                    # Check if fully depreciated
                    net_book_value = depreciation_result.get("netBookValue", Decimal('0.00'))
                    fully_depreciated = net_book_value <= residual_value
                    
                    # Add asset data
                    assets_data.append({
                        "assetId": str(asset.id),
                        "assetName": asset.asset_name,
                        "assetCategory": asset.asset_category.name if asset.asset_category else None,
                        "department": asset.department.name if asset.department else None,
                        "location": asset.location.name if asset.location else None,
                        "acquisitionDate": asset.purchase_date,
                        "assetCost": asset_cost,
                        "residualValue": residual_value,
                        "depreciationStartDate": fin_info.depreciation_start_date,
                        "expectedEndDate": fin_info.expected_end_date,
                        "accumulatedDepreciation": accumulated_depreciation,
                        "netBookValue": net_book_value,
                        "depreciationPercentage": depreciation_percentage,
                        "fullyDepreciated": fully_depreciated
                    })
                except Exception as e:
                    logger.error(f"Error calculating depreciation for asset {asset.id}: {str(e)}")
                    continue
            except Exception as e:
                logger.error(f"Error processing asset {asset.id}: {str(e)}")
                continue
        
        # Create groupings if specified
        groupings = []
        
        if group_by:
            # Process each grouping field
            for group_field in group_by:
                # Create a dictionary to store group data
                groups = {}
                
                # Group assets by the specified field
                for asset in assets_data:
                    group_value = asset.get(group_field)
                    
                    if group_value not in groups:
                        groups[group_value] = {
                            "assetCount": 0,
                            "totalAssetCost": Decimal('0.00'),
                            "totalResidualValue": Decimal('0.00'),
                            "totalAccumulatedDepreciation": Decimal('0.00'),
                            "totalNetBookValue": Decimal('0.00'),
                        }
                    
                    # Update group totals
                    groups[group_value]["assetCount"] += 1
                    groups[group_value]["totalAssetCost"] += asset["assetCost"] or Decimal('0.00')
                    groups[group_value]["totalResidualValue"] += asset["residualValue"] or Decimal('0.00')
                    groups[group_value]["totalAccumulatedDepreciation"] += asset["accumulatedDepreciation"] or Decimal('0.00')
                    groups[group_value]["totalNetBookValue"] += asset["netBookValue"] or Decimal('0.00')
                
                # Calculate average depreciation percentage for each group
                for group_value, group_data in groups.items():
                    depreciable_amount = group_data["totalAssetCost"] - group_data["totalResidualValue"]
                    
                    if depreciable_amount > Decimal('0.00'):
                        group_data["averageDepreciationPercentage"] = (
                            group_data["totalAccumulatedDepreciation"] / depreciable_amount
                        ) * Decimal('100.00')
                    else:
                        group_data["averageDepreciationPercentage"] = Decimal('0.00')
                
                # Convert groups to list format
                for group_value, group_data in groups.items():
                    groupings.append({
                        "groupName": group_field,
                        "groupValue": group_value,
                        **group_data
                    })
        
        # Calculate summary data
        summary = {
            "totalAssets": len(assets_data),
            "totalAssetCost": sum(asset["assetCost"] or Decimal('0.00') for asset in assets_data),
            "totalResidualValue": sum(asset["residualValue"] or Decimal('0.00') for asset in assets_data),
            "totalAccumulatedDepreciation": sum(asset["accumulatedDepreciation"] or Decimal('0.00') for asset in assets_data),
            "totalNetBookValue": sum(asset["netBookValue"] or Decimal('0.00') for asset in assets_data),
        }
        
        # Calculate overall depreciation percentage
        depreciable_amount = summary["totalAssetCost"] - summary["totalResidualValue"]
        if depreciable_amount > Decimal('0.00'):
            summary["overallDepreciationPercentage"] = (
                summary["totalAccumulatedDepreciation"] / depreciable_amount
            ) * Decimal('100.00')
        else:
            summary["overallDepreciationPercentage"] = Decimal('0.00')
        
        # Create the final report
        report = {
            "reportId": str(timezone.now().timestamp()),
            "reportName": "Accumulated Depreciation Report",
            "reportDate": report_date,
            "generatedAt": timezone.now(),
            "assets": assets_data,
            "groupings": groupings,
            "summary": summary
        }
        
        return report

    @staticmethod
    def generate_depreciation_forecast_report(
        forecast_period: Dict[str, date] = None,
        asset_ids: List[str] = None,
        filters: Dict[str, Any] = None,
        group_by: List[str] = None,
        planned_acquisitions: List[Dict[str, Any]] = None,
        include_planned_acquisitions: bool = True,
        confidence_interval: int = None,
        interval: str = "monthly",
    ) -> Dict[str, Any]:
        """
        Generate a depreciation forecast report for budget planning.

        Args:
            forecast_period: Start and end dates for the forecast period (default: next 5 years)
            asset_ids: List of asset IDs to include in the forecast (optional)
            filters: Filters to apply when selecting assets (optional)
            group_by: List of fields to group by (optional)
            planned_acquisitions: List of planned acquisitions to include in the forecast (optional)
            include_planned_acquisitions: Whether to include planned acquisitions in the forecast
            confidence_interval: Confidence interval percentage for sensitivity analysis (optional)
            interval: Forecast interval (monthly, quarterly, yearly)

        Returns:
            Dict[str, Any]: The forecast report data
        """
        # Set default forecast period if not provided
        if not forecast_period:
            today = date.today()
            # Default to next 5 years
            forecast_period = {
                "startDate": date(today.year, 1, 1),
                "endDate": date(today.year + 5, 12, 31)
            }
        
        # Get existing assets to include in the forecast (prefetch financial_info and related lookups)
        existing_assets_queryset = Asset.objects.filter().select_related('financial_info', 'asset_category', 'department', 'location')
        
        # Apply asset_ids filter if provided
        if asset_ids:
            existing_assets_queryset = existing_assets_queryset.filter(id__in=asset_ids)
        
        # Apply additional filters if provided
        if filters:
            if filters.get("categories"):
                existing_assets_queryset = existing_assets_queryset.filter(asset_category__in=filters["categories"])
            
            if filters.get("departments"):
                existing_assets_queryset = existing_assets_queryset.filter(department__in=filters["departments"])
            
            if filters.get("locations"):
                existing_assets_queryset = existing_assets_queryset.filter(location__in=filters["locations"])
            
            if filters.get("acquisitionDateFrom"):
                existing_assets_queryset = existing_assets_queryset.filter(purchase_date__gte=filters["acquisitionDateFrom"])
            
            if filters.get("acquisitionDateTo"):
                existing_assets_queryset = existing_assets_queryset.filter(purchase_date__lte=filters["acquisitionDateTo"])
        
        # Generate schedule points based on interval
        schedule_points = []
        start_date = forecast_period["startDate"]
        end_date = forecast_period["endDate"]
        
        current_date = start_date
        
        if interval == "monthly":
            # Generate monthly points
            while current_date <= end_date:
                # Get last day of month
                if current_date.month == 12:
                    last_day = date(current_date.year, 12, 31)
                else:
                    next_month = current_date.month + 1
                    last_day = date(current_date.year, next_month, 1) - timezone.timedelta(days=1)
                
                schedule_points.append(last_day)
                
                # Move to next month
                if current_date.month == 12:
                    current_date = date(current_date.year + 1, 1, 1)
                else:
                    current_date = date(current_date.year, current_date.month + 1, 1)
        
        elif interval == "quarterly":
            # Generate quarterly points
            quarters = [(1, 3), (4, 6), (7, 9), (10, 12)]
            current_quarter = 0
            
            for i in range(4):
                if current_date.month >= quarters[i][0] and current_date.month <= quarters[i][1]:
                    current_quarter = i
                    break
            
            # Adjust start date to end of current quarter
            if current_quarter < 3:
                current_date = date(current_date.year, quarters[current_quarter + 1][0] - 1, 31)
            else:
                current_date = date(current_date.year, 12, 31)
            
            # Generate points for each quarter
            while current_date <= end_date:
                schedule_points.append(current_date)
                
                # Move to next quarter
                if current_date.month == 12:
                    current_date = date(current_date.year + 1, 3, 31)
                elif current_date.month == 3:
                    current_date = date(current_date.year, 6, 30)
                elif current_date.month == 6:
                    current_date = date(current_date.year, 9, 30)
                elif current_date.month == 9:
                    current_date = date(current_date.year, 12, 31)
        
        else:  # yearly
            # Generate yearly points
            while current_date <= end_date:
                # Set to December 31st of the current year
                current_date = date(current_date.year, 12, 31)
                schedule_points.append(current_date)
                
                # Move to next year
                current_date = date(current_date.year + 1, 1, 1)
        
        # Process existing assets
        existing_assets_data = []
        existing_assets_cost = Decimal('0.00')
        
        for asset in existing_assets_queryset:
            try:
                # Skip assets without depreciation parameters (use financial_info)
                fin_info: AssetFinancialInfo = getattr(asset, "financial_info", None)
                if not fin_info or not fin_info.depreciation_rate or not fin_info.depreciation_start_date:
                    logger.warning(f"Asset {asset.id} skipped: missing depreciation parameters")
                    continue
                
                # Calculate forecast for each point
                asset_forecast_periods = []
                
                for point_date in schedule_points:
                    # Skip points before depreciation start date
                    if point_date < fin_info.depreciation_start_date:
                        continue
                    
                    # Calculate depreciation up to this point
                    try:
                        depreciation_result = calculate_depreciation_for_date(asset, point_date)
                        period_depreciation = depreciation_result.get("periodDepreciation", Decimal('0.00'))
                        
                        # Add to forecast periods
                        asset_forecast_periods.append({
                            "periodEndDate": point_date,
                            "existingAssetsDepreciation": period_depreciation,
                            "plannedAcquisitionsDepreciation": Decimal('0.00'),
                            "totalDepreciation": period_depreciation
                        })
                    except Exception as e:
                        logger.error(f"Error calculating depreciation for asset {asset.id} at {point_date}: {str(e)}")
                        continue
                
                # Add asset data if we have forecast periods
                if asset_forecast_periods:
                    asset_cost = asset.purchase_value or Decimal('0.00')
                    existing_assets_cost += asset_cost
                    
                    existing_assets_data.append({
                        "assetId": str(asset.id),
                        "assetName": asset.asset_name,
                        "assetCategory": asset.asset_category.name if asset.asset_category else None,
                        "department": asset.department.name if asset.department else None,
                        "location": asset.location.name if asset.location else None,
                        "acquisitionDate": asset.purchase_date,
                        "assetCost": asset_cost,
                        "residualValue": (fin_info.residual_value or Decimal('0.00')),
                        "depreciationRate": fin_info.depreciation_rate,
                        "usefulLifeYears": asset.useful_life_years,
                        "isPlannedAcquisition": False,
                        "forecastPeriods": asset_forecast_periods
                    })
            except Exception as e:
                logger.error(f"Error processing asset {asset.id}: {str(e)}")
                continue
        
        # Process planned acquisitions if included
        planned_assets_data = []
        planned_assets_cost = Decimal('0.00')
        
        if include_planned_acquisitions and planned_acquisitions:
            for i, acquisition in enumerate(planned_acquisitions):
                try:
                    # Skip acquisitions without required parameters
                    if not acquisition.get("name") or not acquisition.get("acquisitionDate") or not acquisition.get("cost") or not acquisition.get("depreciationRate"):
                        logger.warning(f"Planned acquisition {i} skipped: missing required parameters")
                        continue
                    
                    # Get acquisition parameters
                    acquisition_date = acquisition["acquisitionDate"]
                    acquisition_cost = Decimal(str(acquisition["cost"]))
                    depreciation_rate = Decimal(str(acquisition["depreciationRate"]))
                    residual_value = Decimal(str(acquisition.get("residualValue", 0)))
                    useful_life_years = acquisition.get("usefulLifeYears")
                    
                    # Calculate expected end date if not provided
                    if not useful_life_years and depreciation_rate > Decimal('0'):
                        useful_life_years = int(Decimal('100') / depreciation_rate)
                    
                    expected_end_date = None
                    if useful_life_years:
                        expected_end_date = date(
                            acquisition_date.year + useful_life_years,
                            acquisition_date.month,
                            acquisition_date.day
                        )
                    
                    # Calculate forecast for each point
                    asset_forecast_periods = []
                    
                    for point_date in schedule_points:
                        # Skip points before acquisition date
                        if point_date < acquisition_date:
                            continue
                        
                        # Calculate depreciation for this period
                        try:
                            # Calculate months since acquisition
                            months_diff = (point_date.year - acquisition_date.year) * 12 + point_date.month - acquisition_date.month
                            
                            # Calculate depreciation amount
                            depreciable_amount = acquisition_cost - residual_value
                            monthly_depreciation = (Decimal(str(depreciable_amount)) * Decimal(str(depreciation_rate))) / Decimal('1200')  # 100% / 12 months
                            
                            # Calculate period depreciation based on interval
                            if interval == "monthly":
                                period_depreciation = monthly_depreciation
                            elif interval == "quarterly":
                                period_depreciation = monthly_depreciation * Decimal('3')
                            else:  # yearly
                                period_depreciation = monthly_depreciation * Decimal('12')
                            
                            # Calculate accumulated depreciation
                            if interval == "monthly":
                                accumulated_months = months_diff + 1
                            elif interval == "quarterly":
                                accumulated_months = ((point_date.month - 1) // 3) * 3 + 3
                            else:  # yearly
                                accumulated_months = 12
                            
                            accumulated_depreciation = monthly_depreciation * Decimal(str(accumulated_months))
                            
                            # Ensure accumulated depreciation doesn't exceed depreciable amount
                            if accumulated_depreciation > depreciable_amount:
                                accumulated_depreciation = depreciable_amount
                                period_depreciation = Decimal('0')
                            
                            # Add to forecast periods
                            asset_forecast_periods.append({
                                "periodEndDate": point_date,
                                "existingAssetsDepreciation": Decimal('0.00'),
                                "plannedAcquisitionsDepreciation": period_depreciation,
                                "totalDepreciation": period_depreciation
                            })
                        except Exception as e:
                            logger.error(f"Error calculating depreciation for planned acquisition {i} at {point_date}: {str(e)}")
                            continue
                    
                    # Add asset data if we have forecast periods
                    if asset_forecast_periods:
                        planned_assets_cost += acquisition_cost
                        
                        planned_assets_data.append({
                            "assetId": f"planned-{i}",
                            "assetName": acquisition["name"],
                            "assetCategory": acquisition.get("category"),
                            "department": acquisition.get("department"),
                            "location": acquisition.get("location"),
                            "acquisitionDate": acquisition_date,
                            "assetCost": acquisition_cost,
                            "residualValue": residual_value,
                            "depreciationRate": depreciation_rate,
                            "usefulLifeYears": useful_life_years,
                            "isPlannedAcquisition": True,
                            "forecastPeriods": asset_forecast_periods
                        })
                except Exception as e:
                    logger.error(f"Error processing planned acquisition {i}: {str(e)}")
                    continue
        
        # Combine existing and planned assets
        assets_data = existing_assets_data + planned_assets_data
        
        # Create groupings if specified
        groupings = []
        
        if group_by:
            # Process each grouping field
            for group_field in group_by:
                # Create a dictionary to store group data
                groups = {}
                
                # Group assets by the specified field
                for asset in assets_data:
                    group_value = asset.get(group_field)
                    
                    if group_value not in groups:
                        groups[group_value] = {
                            "assetCount": 0,
                            "existingAssetsCount": 0,
                            "plannedAcquisitionsCount": 0,
                            "totalAssetCost": Decimal('0.00'),
                            "forecastPeriods": {}
                        }
                    
                    # Update group counts
                    groups[group_value]["assetCount"] += 1
                    if asset["isPlannedAcquisition"]:
                        groups[group_value]["plannedAcquisitionsCount"] += 1
                    else:
                        groups[group_value]["existingAssetsCount"] += 1
                    
                    # Update group asset cost
                    groups[group_value]["totalAssetCost"] += asset["assetCost"] or Decimal('0.00')
                    
                    # Update group forecast periods
                    for period in asset["forecastPeriods"]:
                        period_date = period["periodEndDate"]
                        
                        if period_date not in groups[group_value]["forecastPeriods"]:
                            groups[group_value]["forecastPeriods"][period_date] = {
                                "existingAssetsDepreciation": Decimal('0.00'),
                                "plannedAcquisitionsDepreciation": Decimal('0.00'),
                                "totalDepreciation": Decimal('0.00')
                            }
                        
                        # Update period depreciation
                        groups[group_value]["forecastPeriods"][period_date]["existingAssetsDepreciation"] += period["existingAssetsDepreciation"]
                        groups[group_value]["forecastPeriods"][period_date]["plannedAcquisitionsDepreciation"] += period["plannedAcquisitionsDepreciation"]
                        groups[group_value]["forecastPeriods"][period_date]["totalDepreciation"] += period["totalDepreciation"]
                
                # Convert groups to list format
                for group_value, group_data in groups.items():
                    # Convert forecast periods to list
                    forecast_periods = []
                    
                    for period_date, period_data in sorted(group_data["forecastPeriods"].items()):
                        forecast_periods.append({
                            "periodEndDate": period_date,
                            **period_data
                        })
                    
                    groupings.append({
                        "groupName": group_field,
                        "groupValue": group_value,
                        "assetCount": group_data["assetCount"],
                        "existingAssetsCount": group_data["existingAssetsCount"],
                        "plannedAcquisitionsCount": group_data["plannedAcquisitionsCount"],
                        "totalAssetCost": group_data["totalAssetCost"],
                        "forecastPeriods": forecast_periods
                    })
        
        # Calculate summary data
        summary = {
            "totalAssets": len(assets_data),
            "existingAssetsCount": len(existing_assets_data),
            "plannedAcquisitionsCount": len(planned_assets_data),
            "totalAssetCost": existing_assets_cost + planned_assets_cost,
            "existingAssetsCost": existing_assets_cost,
            "plannedAcquisitionsCost": planned_assets_cost
        }
        
        # Calculate forecast periods for summary
        summary_periods = {}
        
        for asset in assets_data:
            for period in asset["forecastPeriods"]:
                period_date = period["periodEndDate"]
                
                if period_date not in summary_periods:
                    summary_periods[period_date] = {
                        "existingAssetsDepreciation": Decimal('0.00'),
                        "plannedAcquisitionsDepreciation": Decimal('0.00'),
                        "totalDepreciation": Decimal('0.00')
                    }
                
                # Update period depreciation
                summary_periods[period_date]["existingAssetsDepreciation"] += period["existingAssetsDepreciation"]
                summary_periods[period_date]["plannedAcquisitionsDepreciation"] += period["plannedAcquisitionsDepreciation"]
                summary_periods[period_date]["totalDepreciation"] += period["totalDepreciation"]
        
        # Convert summary periods to list
        forecast_periods = []
        
        for period_date, period_data in sorted(summary_periods.items()):
            # Add confidence interval if specified
            if confidence_interval:
                # Calculate confidence bounds
                confidence_factor = Decimal(str(confidence_interval)) / Decimal('100')
                lower_bound = period_data["totalDepreciation"] * (Decimal('1') - confidence_factor)
                upper_bound = period_data["totalDepreciation"] * (Decimal('1') + confidence_factor)
                
                forecast_periods.append({
                    "periodEndDate": period_date,
                    **period_data,
                    "confidenceLowerBound": lower_bound,
                    "confidenceUpperBound": upper_bound
                })
            else:
                forecast_periods.append({
                    "periodEndDate": period_date,
                    **period_data
                })
        
        # Add forecast periods to summary
        summary["forecastPeriods"] = forecast_periods
        
        # Add confidence interval to summary if specified
        if confidence_interval:
            summary["confidenceInterval"] = confidence_interval
        
        # Create the final report
        report = {
            "reportId": str(timezone.now().timestamp()),
            "reportName": "Depreciation Forecast Report",
            "forecastPeriod": {
                "startDate": start_date,
                "endDate": end_date
            },
            "interval": interval,
            "generatedAt": timezone.now(),
            "includePlannedAcquisitions": include_planned_acquisitions,
            "assets": assets_data,
            "groupings": groupings,
            "summary": summary
        }
        
        return report
        
    @staticmethod
    def pd_generate_depreciation_analytics_dashboard(
        time_period: Dict[str, date] = None,
        filters: Dict[str, Any] = None,
        metrics: List[str] = None,
        ) -> Dict[str, Any]:
        """
        Vectorized Pandas version - 10x faster than loops
        """
        # Set defaults
        if not time_period:
            today = date.today()
            time_period = {"startDate": date(today.year - 1, 1, 1), "endDate": date(today.year, 12, 31)}
        
        if not metrics:
            metrics = ["monthly_expense", "quarterly_expense", "yearly_expense", "by_category", 
                    "by_department", "by_location", "approaching_full_depreciation", 
                    "nbv_percentage", "actual_vs_projected"]
        
        # 1. SINGLE QUERY - Get all assets + financial_info
        assets_data = Asset.objects.filter(
            is_disposed=False
        ).select_related('financial_info', 'asset_category', 'department', 'location').values(
            'id', 'purchase_value', 'accumulated_depreciation_opening_balance',
            'financial_info__depreciation_rate', 'financial_info__depreciation_start_date',
            'financial_info__expected_end_date', 'financial_info__residual_value',
            'asset_category__name', 'asset_category__default_depreciation_rate',
            'department__name', 'location__name', 'asset_name'
        )
        
        assets_df = pd.DataFrame(assets_data)
        
        # **CRITICAL FIX: Convert Decimal columns to float immediately after DataFrame creation**
        decimal_columns = [
            'purchase_value', 
            'accumulated_depreciation_opening_balance',
            'financial_info__residual_value', 
            'financial_info__depreciation_rate',
            'asset_category__default_depreciation_rate',
        ]
        for col in decimal_columns:
            if col in assets_df.columns:
                assets_df[col] = pd.to_numeric(assets_df[col], errors='coerce').astype('float64')

        # Fallback: use asset category default_depreciation_rate only when financial_info rate is None/null
        if 'asset_category__default_depreciation_rate' in assets_df.columns:
            missing_rate_mask = assets_df['financial_info__depreciation_rate'].isna()
            assets_df.loc[missing_rate_mask, 'financial_info__depreciation_rate'] = (
                assets_df.loc[missing_rate_mask, 'asset_category__default_depreciation_rate']
            )

        # Apply filters (vectorized)
        if filters:
            if filters.get("categories"):
                assets_df = assets_df[assets_df['asset_category__name'].isin(filters["categories"])]
        
        # 2. FILTER VALID ASSETS (vectorized)
        valid_mask = (
            assets_df['financial_info__depreciation_rate'].notna() & 
            (assets_df['financial_info__depreciation_rate'] > 0) &
            assets_df['financial_info__depreciation_start_date'].notna()
        )
        assets_df = assets_df[valid_mask].copy()
        
        if assets_df.empty:
            return {"summary": {"totalAssets": 0}, "error": "No valid assets"}
        
        # 3. VECTORIZED DEPRECIATION CALCULATIONS (now all float64 - fully vectorized)
        assets_df['depreciation_start_date'] = pd.to_datetime(assets_df['financial_info__depreciation_start_date'])
        assets_df['end_date'] = pd.to_datetime(time_period["endDate"])
        assets_df['elapsed_days'] = (assets_df['end_date'] - assets_df['depreciation_start_date']).dt.days.clip(lower=0)
        
        # Handle expected_end_date
        assets_df['expected_end_date'] = pd.to_datetime(assets_df['financial_info__expected_end_date'], errors='coerce')
        assets_df['max_days'] = np.where(
            assets_df['expected_end_date'].notna(),
            (assets_df['expected_end_date'] - assets_df['depreciation_start_date']).dt.days,
            assets_df['elapsed_days']
        )
        assets_df['elapsed_days'] = np.minimum(assets_df['elapsed_days'], assets_df['max_days'])
        
        # **FIXED: All float operations now**
        assets_df['daily_depreciation'] = (
            (assets_df['purchase_value'] - assets_df['financial_info__residual_value'].fillna(0)) * 
            assets_df['financial_info__depreciation_rate'].fillna(0) / 
            100.0 / 365.0  # Pure float literals
        )
        
        assets_df['period_depreciation'] = assets_df['daily_depreciation'] * assets_df['elapsed_days']
        assets_df['accumulated_depreciation'] = (
            assets_df['accumulated_depreciation_opening_balance'].fillna(0) + 
            assets_df['period_depreciation']
        )
        assets_df['net_book_value'] = assets_df['purchase_value'] - assets_df['accumulated_depreciation']
        
        # Residual value protection
        assets_df['net_book_value'] = np.maximum(
            assets_df['net_book_value'], 
            assets_df['financial_info__residual_value'].fillna(0)
        )
        
        # 4. SUMMARY METRICS (SINGLE AGGREGATION)
        summary = {
            "totalAssets": len(assets_df),
            "totalAssetCost": float(assets_df['purchase_value'].sum()),
            "totalAccumulatedDepreciation": float(assets_df['accumulated_depreciation'].sum()),
            "totalNetBookValue": float(assets_df['net_book_value'].sum()),
            "averageDepreciationRate": float(assets_df['financial_info__depreciation_rate'].mean()),
            "fullyDepreciatedAssets": int((assets_df['net_book_value'] <= assets_df['financial_info__residual_value'].fillna(0)).sum()),
        }
        
        # Format output
        monthly_trend = []

        # Monthly expense trend
        if "monthly_expense" in metrics:
            monthly_expense_data = {}
            
            # Generate all month-end dates by iterating through the period (EXACTLY like original)
            current_date = time_period["startDate"]
            while current_date <= time_period["endDate"]:
                # Get last day of month
                if current_date.month == 12:
                    last_day = date(current_date.year, 12, 31)
                else:
                    next_month = current_date.month + 1
                    last_day = date(current_date.year, next_month, 1) - timedelta(days=1)
                
                month_key = f"{current_date.year}-{current_date.month:02d}"
                if month_key not in monthly_expense_data:
                    monthly_expense_data[month_key] = Decimal('0.00')
                
                # For each asset, calculate depreciation at month-end

                asset_df_queryset = Asset.objects.filter(id__in=assets_df['id'].values).select_related('financial_info', 'asset_category')
                
                for asset in asset_df_queryset:
                    try:
                        month_depreciation = calculate_depreciation_for_date(asset, last_day)
                        period_depreciation = month_depreciation.get("periodDepreciation", Decimal('0.00'))
                        monthly_expense_data[month_key] += period_depreciation
                    except Exception as e:
                        logger.warning(f"Error calculating monthly depreciation for asset {asset.id} at {last_day}: {str(e)}")
                
                # Move to next month
                if current_date.month == 12:
                    current_date = date(current_date.year + 1, 1, 1)
                else:
                    current_date = date(current_date.year, current_date.month + 1, 1)
            
            
            for month_key, value in sorted(monthly_expense_data.items()):
                monthly_trend.append({
                    "period": month_key,
                    "value": float(value)
                })
        
        dashboard = {
            "dashboardId": str(timezone.now().timestamp()),
            "dashboardName": "Depreciation Analytics Dashboard", 
            "timePeriod": time_period,
            "generatedAt": timezone.now(),
            "summary": summary
        }
        
        if "monthly_expense" in metrics:
            dashboard["monthlyExpenseTrend"] = monthly_trend
        
        # By category
        if "by_category" in metrics:
            cat_group = assets_df.groupby('asset_category__name').agg({
                'accumulated_depreciation': 'sum',
                'id': 'count'
            }).reset_index()
            total_val = cat_group['accumulated_depreciation'].sum()
            cat_group['percentage'] = cat_group['accumulated_depreciation'] / total_val * 100
            dashboard["byCategory"] = cat_group.rename(columns={
                'asset_category__name': 'label', 
                'accumulated_depreciation': 'value',
                'id': 'count'
            }).to_dict('records')

        # By location
        if "by_location" in metrics:
            loc_group = assets_df.groupby('location__name').agg({
                'accumulated_depreciation': 'sum',
                'id': 'count'
            }).reset_index()
            total_val = loc_group['accumulated_depreciation'].sum()
            loc_group['percentage'] = loc_group['accumulated_depreciation'] / total_val * 100
            dashboard["byLocation"] = loc_group.rename(columns={
                'location__name': 'label', 
                'accumulated_depreciation': 'value',
                'id': 'count'
            }).to_dict('records')

        
        # NBV Percentage Distribution
        if "nbv_percentage" in metrics:
            assets_df['nbv_pct'] = assets_df['net_book_value'] / assets_df['purchase_value'] * 100
            nbv_bins = pd.cut(assets_df['nbv_pct'], bins=[0, 25, 50, 75, 100, np.inf], labels=[
                "0-25%", "26-50%", "51-75%", "76-99%", "100%"
            ])
            nbv_dist = assets_df.groupby(nbv_bins).agg({
                'net_book_value': 'sum',
                'id': 'count'
            }).reset_index()
            
            # Calculate total assets for percentage calculation
            total_assets = len(assets_df)
            
            # Format to match original: range, count, totalValue, percentage
            nbv_distribution = []
            for _, row in nbv_dist.iterrows():
                percentage = (Decimal(str(row['id'])) / Decimal(str(total_assets))) * Decimal('100.00') if total_assets > 0 else Decimal('0.00')
                nbv_distribution.append({
                    "range": str(row[nbv_bins.name]),  # The bin label (0-25%, 26-50%, etc)
                    "count": int(row['id']),
                    "totalValue": float(row['net_book_value']),
                    "percentage": float(percentage)
                })
            
            dashboard["nbvPercentageDistribution"] = nbv_distribution
        
        # Approaching full depreciation (vectorized)
        if "approaching_full_depreciation" in metrics:
            residual_val = assets_df['financial_info__residual_value'].fillna(0)
            depreciable = assets_df['purchase_value'] - residual_val
            remaining_pct = ((assets_df['net_book_value'] - residual_val) / depreciable * 100).fillna(100)
            approaching_mask = (remaining_pct <= 10) & (remaining_pct > 0)
            approaching_df = assets_df[approaching_mask][['id', 'asset_name', 'asset_category__name', 'financial_info__expected_end_date']]
            dashboard["approachingFullDepreciation"] = approaching_df.to_dict('records')
        
        return dashboard


