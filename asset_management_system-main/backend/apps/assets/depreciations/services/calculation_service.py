"""
Service module for depreciation calculations.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta
from django.utils.translation import gettext_lazy as _
# from django.db import transaction   # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationCalculation, NBVHistory
from apps.assets.depreciations.services.category_depreciation_service import CategoryDepreciationService
from apps.assets.financial_info.models import AssetFinancialInfo

import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

def calculate_depreciable_amount(asset:Asset, calculation_date=None):
    """
    Calculate the depreciable amount for an asset.
    
    Depreciable amount = Asset Cost - Residual Value
    
    Args:
        asset: The asset object
        calculation_date: Date for the calculation (defaults to today)
    
    Returns:
        dict: Dictionary containing calculation results
    """
    # Set default calculation date to today if not provided
    if calculation_date is None:
        calculation_date = date.today()

    
    # prefer financial_info values when present
    fin = asset.financial_info if hasattr(asset, 'financial_info') else None

    # Get asset cost and residual value
    asset_cost = asset.purchase_value or Decimal('0.00')
    residual_value = fin.residual_value if fin and fin.residual_value is not None else Decimal('0.00')
    
    # Ensure residual value is not greater than asset cost
    if residual_value >= asset_cost:
        depreciable_amount = Decimal('0.00')
    else:
        depreciable_amount = asset_cost - residual_value
    
    # Create calculation result
    result = {
        "assetId": str(asset.id),
        "assetCost": asset_cost,
        "residualValue": residual_value,
        "depreciableAmount": depreciable_amount,
        "calculationDate": calculation_date
    }
    
    return result


def calculate_annual_depreciation(asset:Asset, calculation_date=None):
    """
    Calculate the annual depreciation for an asset.
    
    Annual Depreciation = Depreciable Amount * Depreciation Rate
    
    Args:
        asset: The asset object
        calculation_date: Date for the calculation (defaults to today)
    
    Returns:
        dict: Dictionary containing calculation results
    """
    # Set default calculation date to today if not provided
    if calculation_date is None:
        calculation_date = date.today()
    
    # Get depreciable amount
    depreciable_amount_result = calculate_depreciable_amount(asset, calculation_date)
    depreciable_amount = depreciable_amount_result["depreciableAmount"]
    
    # Get effective depreciation rate (asset-level takes precedence over category default)
    depreciation_rate = CategoryDepreciationService.get_effective_depreciation_rate(asset)

    if depreciation_rate is None:
        raise ValueError(_("Depreciation rate is not set for this asset or its category"))

    if depreciation_rate < 0:
        raise ValueError(_("Depreciation rate cannot be negative"))

    # Calculate annual depreciation
    if depreciation_rate == 0:
        annual_depreciation = Decimal('0.00')
    else:
        annual_depreciation = depreciable_amount * (depreciation_rate / Decimal('100.00'))
    
    # Create calculation result
    result = {
        **depreciable_amount_result,
        "depreciationRate": depreciation_rate,
        "annualDepreciation": annual_depreciation
    }
    
    return result


def calculate_daily_depreciation_rate(asset:Asset, calculation_date=None):
    """
    Calculate the daily depreciation rate for an asset.
    
    Daily Depreciation = Annual Depreciation / 365
    
    Args:
        asset: The asset object
        calculation_date: Date for the calculation (defaults to today)
    
    Returns:
        dict: Dictionary containing calculation results
    """
    # Set default calculation date to today if not provided
    if calculation_date is None:
        calculation_date = date.today()
    
    # Get annual depreciation
    annual_depreciation_result = calculate_annual_depreciation(asset, calculation_date)
    annual_depreciation = annual_depreciation_result["annualDepreciation"]
    
    # Calculate daily depreciation (using 365 days for all years including leap years)
    if annual_depreciation <= 0:
        daily_depreciation = Decimal('0.00')
    else:
        # Use high precision for calculation to avoid rounding errors
        daily_depreciation = annual_depreciation / Decimal('365.00')
    
    # Create calculation result
    result = {
        **annual_depreciation_result,
        "dailyDepreciation": daily_depreciation
    }
    
    return result


def calculate_depreciation_for_date(asset:Asset, report_date=None):
    """
    Calculate the total depreciation for an asset up to a specific date.
    
    The calculation:
    1. Calculates the elapsed days between the Depreciation Start Date and the Report Date
    2. Ensures elapsed days does not exceed days until Expected End Date
    3. Multiplies the daily depreciation rate by the elapsed days
    4. Adds this to any Accumulated Depreciation Opening Balance
    5. Ensures the Net Book Value doesn't fall below the Residual Value
    
    Args:
        asset: The asset object
        report_date: Date for the calculation (defaults to today)
    
    Returns:
        dict: Dictionary containing calculation results
    """
    # Set default report date to today if not provided
    if report_date is None:
        report_date = date.today()
    
    # Get daily depreciation rate
    daily_depreciation_result = calculate_daily_depreciation_rate(asset, report_date)
    daily_depreciation = daily_depreciation_result["dailyDepreciation"]
    
    fin = asset.financial_info if hasattr(asset, 'financial_info') else None

    # Get depreciation start date with fallbacks: financial info, asset creation date
    depreciation_start_date = None
    expected_end_date = None

    if fin and getattr(fin, 'depreciation_start_date', None) is not None:
        depreciation_start_date = fin.depreciation_start_date
    elif getattr(asset, 'created_at', None) is not None:
        depreciation_start_date = asset.created_at.date() if isinstance(asset.created_at, datetime) else asset.created_at

    if fin and getattr(fin, 'expected_end_date', None) is not None:
        expected_end_date = fin.expected_end_date
    elif fin and getattr(fin, 'expected_date', None) is not None:
        expected_end_date = fin.expected_date
    else:
        expected_end_date = CategoryDepreciationService.get_effective_expected_end_date(asset)

    # Get asset cost and effective residual value
    asset_cost = daily_depreciation_result["assetCost"]
    residual_value = CategoryDepreciationService.get_effective_residual_value(asset)
    
    # Check if depreciation parameters are set
    if depreciation_start_date is None:
        raise ValueError(_("Depreciation start date is not set for this asset and asset creation date cannot be determined"))
    
    # If report date is before depreciation start date, no depreciation has occurred
    if depreciation_start_date is not None and report_date < depreciation_start_date:
        accumulated_depreciation = asset.accumulated_depreciation_opening_balance or Decimal('0.00')
        
        # Calculate net book value
        net_book_value = asset_cost - accumulated_depreciation
        
        # Apply residual value protection
        if net_book_value < residual_value:
            net_book_value = residual_value
        
        # Create calculation result
        result = {
            **daily_depreciation_result,
            "reportDate": report_date,
            "elapsedDays": 0,
            "accumulatedDepreciation": accumulated_depreciation,
            "netBookValue": net_book_value,
            "residualValue": residual_value
        }
        
        return result
    
    # Calculate elapsed days
    elapsed_days = (report_date - depreciation_start_date).days
    
    # If expected end date is set, ensure elapsed days doesn't exceed it
    if expected_end_date and expected_end_date > depreciation_start_date:
        max_days = (expected_end_date - depreciation_start_date).days
        elapsed_days = min(elapsed_days, max_days)
    
    # Get accumulated depreciation opening balance
    accumulated_depreciation_opening_balance = asset.accumulated_depreciation_opening_balance or Decimal('0.00')
    
    # Calculate maximum allowable depreciation to reach residual value
    max_depreciation = asset_cost - residual_value - accumulated_depreciation_opening_balance
    
    # Calculate depreciation up to the report date
    period_depreciation = daily_depreciation * Decimal(str(elapsed_days))
    
    # Check if this would exceed the maximum allowable depreciation
    if period_depreciation > max_depreciation and max_depreciation > Decimal('0.00'):
        period_depreciation = max_depreciation
        
        # Log that residual value has been reached
        logger.info(f"Asset {asset.asset_name} (ID: {asset}) has reached its residual value of {residual_value} during depreciation calculation")
    
    # Add accumulated depreciation opening balance
    accumulated_depreciation = accumulated_depreciation_opening_balance + period_depreciation
    
    # Calculate net book value
    net_book_value = asset_cost - accumulated_depreciation
    
    # Apply residual value protection (should be redundant with the above check, but added for safety)
    if net_book_value < residual_value:
        net_book_value = residual_value
    
    # Create calculation result
    result = {
        **daily_depreciation_result,
        "reportDate": report_date,
        "elapsedDays": elapsed_days,
        "periodDepreciation": period_depreciation,
        "accumulatedDepreciation": accumulated_depreciation,
        "netBookValue": net_book_value,
        "residualValue": residual_value
    }
    
    return result


def store_calculation_result(asset:Asset, calculation_data, user=None):
    """
    Store the calculation result in the database.
    
    Args:
        asset: The asset object
        calculation_data: Dictionary containing calculation results
        user: User who performed the calculation
    
    Returns:
        DepreciationCalculation: The created calculation record
    """
    # Get the asset
    fin: AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None
    if 'depreciationRate' in calculation_data and calculation_data['depreciationRate'] is not None:
        depreciation_rate = Decimal(str(calculation_data['depreciationRate']))
    elif fin and fin.depreciation_rate is not None:
        depreciation_rate = fin.depreciation_rate 
    else:
        depreciation_rate = Decimal('0.00')
    
    # Create calculation record
    with transaction.atomic():
        calculation = DepreciationCalculation.objects.create(
            asset=asset,
            calculation_date=calculation_data.get('calculationDate', calculation_data.get('reportDate', date.today())),
            asset_cost=calculation_data.get('assetCost', Decimal('0.00')),
            residual_value=calculation_data.get('residualValue', Decimal('0.00')),
            depreciable_amount=calculation_data.get('depreciableAmount', Decimal('0.00')),
            depreciation_rate=depreciation_rate,
            annual_depreciation=calculation_data.get('annualDepreciation', Decimal('0.00')),
            daily_depreciation=calculation_data.get('dailyDepreciation', Decimal('0.00')),
            elapsed_days=calculation_data.get('elapsedDays'),
            period_depreciation=calculation_data.get('periodDepreciation'),
            accumulated_depreciation=calculation_data.get('accumulatedDepreciation'),
            net_book_value=calculation_data.get('netBookValue'),
            created_by=user
        )
        # Keep asset.current_value in sync with the latest calculation
        if "netBookValue" in calculation_data:
            asset.current_value = Decimal(str(calculation_data["netBookValue"]))
            asset.save(update_fields=["current_value"])
    
    return calculation


def recalculate_depreciation_for_date(asset:Asset, report_date=None, params=None):
    """
    Calculate depreciation up to `report_date` using optional overrides.

    - params: optional dict (camelCase or snake_case) supplying any of:
      depreciationRate / depreciation_rate,
      depreciationStartDate / depreciation_start_date,
      expectedEndDate / expected_end_date,
      residualValue / residual_value,
      accumulatedDepreciationOpeningBalance / accumulated_depreciation_opening_balance,
      assetCost / asset_cost (purchase_value)
    - asset_obj: optional Asset instance to avoid DB lookup
    - fin_obj: optional AssetFinancialInfo instance to avoid DB lookup

    If a value is missing in params, the function falls back to fin_obj then asset_obj then DB.
    Returns a dict compatible with existing callers.
    """
    # helpers
    def _get_param(d, *keys, default=None):
        if not d:
            return default
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return default

    def _parse_date(v):
        if v is None:
            return None
        if isinstance(v, date):
            return v
        try:
            return date.fromisoformat(str(v))
        except Exception:
            raise ValueError(f"Invalid date value: {v}")

    def _parse_decimal(v, default=None):
        if v is None:
            return default
        if isinstance(v, Decimal):
            return v
        try:
            return Decimal(str(v))
        except Exception:
            raise ValueError(f"Invalid numeric value: {v}")

    # default report date
    if report_date is None:
        report_date = date.today()


    # resolve fin (use provided fin_obj or DB)
    fin: AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None

    # read params (support camelCase and snake_case)
    depr_rate_param = _get_param(params, 'depreciationRate', 'depreciation_rate', None)
    depr_start_param = _get_param(params, 'depreciationStartDate', 'depreciation_start_date', None)
    expected_end_param = _get_param(params, 'expectedEndDate', 'expected_end_date', None)
    residual_param = _get_param(params, 'residualValue', 'residual_value', None)
    acc_opening_param = _get_param(params, 'accumulatedDepreciationOpeningBalance', 'accumulated_depreciation_opening_balance', None)
    asset_cost_param = _get_param(params, 'assetCost', 'asset_cost', None)

    # coerce types
    depreciation_rate = _parse_decimal(depr_rate_param, None) if depr_rate_param is not None else None
    depreciation_start_date = _parse_date(depr_start_param)
    expected_end_date = _parse_date(expected_end_param)
    residual_value = _parse_decimal(residual_param, None) if residual_param is not None else None
    accumulated_depreciation_opening_balance = _parse_decimal(acc_opening_param, None) if acc_opening_param is not None else None
    asset_cost_param = _parse_decimal(asset_cost_param, None) if asset_cost_param is not None else None

    # fallbacks (params -> fin -> asset -> category/default)
    if depreciation_rate is None:
        if fin and getattr(fin, 'depreciation_rate', None) is not None:
            depreciation_rate = fin.depreciation_rate
        elif getattr(asset, 'depreciation_rate', None) is not None:
            depreciation_rate = fin.depreciation_rate
        elif getattr(asset, 'asset_category', None) and getattr(asset.asset_category, 'default_depreciation_rate', None) is not None:
            depreciation_rate = asset.asset_category.default_depreciation_rate
        else:
            depreciation_rate = Decimal('0.00')

    if depreciation_start_date is None:
        if fin and getattr(fin, 'depreciation_start_date', None) is not None:
            depreciation_start_date = fin.depreciation_start_date
        elif getattr(asset, 'created_at', None) is not None:
            depreciation_start_date = asset.created_at.date() if isinstance(asset.created_at, datetime) else asset.created_at

    if expected_end_date is None:
        if fin and getattr(fin, 'expected_end_date', None) is not None:
            expected_end_date = fin.expected_end_date
        elif fin and getattr(fin, 'expected_date', None) is not None:
            expected_end_date = fin.expected_date
        else:
            expected_end_date = CategoryDepreciationService.get_effective_expected_end_date(asset)

    if residual_value is None:
        if fin and getattr(fin, 'residual_value', None) is not None:
            residual_value = fin.residual_value
        elif getattr(asset, 'residual_value', None) is not None:
            residual_value = asset.residual_value
        else:
            # fall back to category percentage if available and purchase_value exists
            if getattr(asset, 'asset_category', None) and getattr(asset.asset_category, 'default_residual_value_percentage', None) is not None and getattr(asset, 'purchase_value', None) is not None:
                percentage = asset.asset_category.default_residual_value_percentage
                residual_value = (asset.purchase_value * (Decimal(str(percentage)) / Decimal('100.00')))
            else:
                residual_value = Decimal('0.00')

    if accumulated_depreciation_opening_balance is None:
        if fin and getattr(fin, 'acc_depreciation', None) is not None:
            accumulated_depreciation_opening_balance = fin.acc_depreciation
        else:
            accumulated_depreciation_opening_balance = Decimal('0.00')

    if asset_cost_param is None:
        asset_cost = asset.purchase_value or Decimal('0.00')
    else:
        asset_cost = asset_cost_param

    # ensure Decimal types
    depreciation_rate = Decimal(depreciation_rate) if depreciation_rate is not None else Decimal('0.00')
    residual_value = Decimal(residual_value) if residual_value is not None else Decimal('0.00')
    accumulated_depreciation_opening_balance = Decimal(accumulated_depreciation_opening_balance) if accumulated_depreciation_opening_balance is not None else Decimal('0.00')
    asset_cost = Decimal(asset_cost)

    # Compute depreciable amount
    if residual_value >= asset_cost:
        depreciable_amount = Decimal('0.00')
    else:
        depreciable_amount = asset_cost - residual_value

    # Annual / daily depreciation
    if depreciation_rate <= 0 or depreciable_amount <= 0:
        annual_depreciation = Decimal('0.00')
    else:
        annual_depreciation = (depreciable_amount * (depreciation_rate / Decimal('100.00')))

    daily_depreciation = annual_depreciation / Decimal('365.00') if annual_depreciation > 0 else Decimal('0.00')

    # start date required
    if not depreciation_start_date:
        raise ValueError(_("Depreciation start date is not set for this asset"))

    # if report before start -> no period depreciation
    if report_date < depreciation_start_date:
        elapsed_days = 0
        period_depreciation = Decimal('0.00')
        accumulated_depreciation = accumulated_depreciation_opening_balance
    else:
        elapsed_days = (report_date - depreciation_start_date).days
        # clamp by expected_end_date if present
        if expected_end_date and expected_end_date > depreciation_start_date:
            max_days = (expected_end_date - depreciation_start_date).days
            elapsed_days = min(elapsed_days, max_days)

        period_depreciation = daily_depreciation * Decimal(str(elapsed_days))

        # cap so NBV not below residual value
        max_depreciation = asset_cost - residual_value - accumulated_depreciation_opening_balance
        if max_depreciation < Decimal('0.00'):
            max_depreciation = Decimal('0.00')

        if period_depreciation > max_depreciation and max_depreciation > Decimal('0.00'):
            period_depreciation = max_depreciation
            logger.info(f"Asset {getattr(asset,'asset_name',asset.id)} (ID: {asset.id}) reached residual value {residual_value} during calculation")

        accumulated_depreciation = accumulated_depreciation_opening_balance + period_depreciation

    # compute NBV and protect residual
    net_book_value = asset_cost - accumulated_depreciation
    if net_book_value < residual_value:
        net_book_value = residual_value

    # result shape compatible with existing code
    result = {
        "assetId": str(asset.id),
        "assetCost": asset_cost,
        "residualValue": residual_value,
        "depreciableAmount": depreciable_amount,
        "calculationDate": report_date,
        "depreciationRate": depreciation_rate,
        "annualDepreciation": annual_depreciation,
        "dailyDepreciation": daily_depreciation,
        "reportDate": report_date,
        "elapsedDays": elapsed_days,
        "periodDepreciation": period_depreciation,
        "accumulatedDepreciation": accumulated_depreciation,
        "netBookValue": net_book_value
    }

    return result


def recalculate_depreciation_after_parameter_changes(asset:Asset, old_parameters, new_parameters, report_date=None):
    """
    Recalculate depreciation after parameter changes and provide a comparison.
    
    Args:
        asset: The asset object
        old_parameters: Dictionary containing old depreciation parameters
        new_parameters: Dictionary containing new depreciation parameters
        report_date: Date for the calculation (defaults to today)
    
    Returns:
        dict: Dictionary containing comparison of before and after values
    """

    # Set default report date to today if not provided
    if report_date is None:
        report_date = date.today()
    
    fin:AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None
    
    # Store original parameters
    original_depreciation_rate = fin.depreciation_rate
    original_depreciation_start_date = fin.depreciation_start_date
    original_expected_end_date = fin.expected_end_date
    original_residual_value = fin.residual_value
    original_accumulated_depreciation_opening_balance = asset.accumulated_depreciation_opening_balance
    
    # Calculate depreciation with old parameters
    try:
        # Temporarily set asset parameters to old values
        fin.depreciation_rate = old_parameters.get('depreciation_rate', original_depreciation_rate)
        fin.depreciation_start_date = old_parameters.get('depreciation_start_date', original_depreciation_start_date)
        fin.expected_end_date = old_parameters.get('expected_end_date', original_expected_end_date)
        fin.residual_value = old_parameters.get('residual_value', original_residual_value)
        asset.accumulated_depreciation_opening_balance = old_parameters.get(
            'accumulated_depreciation_opening_balance',
            original_accumulated_depreciation_opening_balance
        )
        #here always use the asset_id to calculate the depreciation which is again read from the db. which should be used the assigned values instead.
        # Calculate depreciation with old parameters
        old_calculation = recalculate_depreciation_for_date(asset, report_date, params=old_parameters)
        
    finally:    
        # Restore original parameters
        fin.depreciation_rate = original_depreciation_rate
        fin.depreciation_start_date = original_depreciation_start_date
        fin.expected_end_date = original_expected_end_date
        fin.residual_value = original_residual_value
        asset.accumulated_depreciation_opening_balance = original_accumulated_depreciation_opening_balance
    
    # Calculate depreciation with new parameters
    try:
        # Temporarily set asset parameters to new values
        fin.depreciation_rate = new_parameters.get('depreciation_rate', original_depreciation_rate)
        fin.depreciation_start_date = new_parameters.get('depreciation_start_date', original_depreciation_start_date)
        fin.expected_end_date = new_parameters.get('expected_end_date', original_expected_end_date)
        fin.residual_value = new_parameters.get('residual_value', original_residual_value)
        asset.accumulated_depreciation_opening_balance = new_parameters.get(
            'accumulated_depreciation_opening_balance',
            original_accumulated_depreciation_opening_balance
        )
        
        # Calculate depreciation with new parameters
        new_calculation = recalculate_depreciation_for_date(asset, report_date, params=new_parameters)
    finally:
        # Restore original parameters
        fin.depreciation_rate = original_depreciation_rate
        fin.depreciation_start_date = original_depreciation_start_date
        fin.expected_end_date = original_expected_end_date
        fin.residual_value = original_residual_value
        asset.accumulated_depreciation_opening_balance = original_accumulated_depreciation_opening_balance
    
    # Create comparison result
    comparison = {
        "assetId": str(asset.id),
        "assetName": asset.asset_name,
        "reportDate": report_date,
        "oldParameters": {
            "depreciationRate": old_parameters.get('depreciation_rate', original_depreciation_rate),
            "depreciationStartDate": old_parameters.get('depreciation_start_date', original_depreciation_start_date),
            "expectedEndDate": old_parameters.get('expected_end_date', original_expected_end_date),
            "residualValue": old_parameters.get('residual_value', original_residual_value),
            "accumulatedDepreciationOpeningBalance": old_parameters.get(
                'accumulated_depreciation_opening_balance',
                original_accumulated_depreciation_opening_balance
            ),
        },
        "newParameters": {
            "depreciationRate": new_parameters.get('depreciation_rate', original_depreciation_rate),
            "depreciationStartDate": new_parameters.get('depreciation_start_date', original_depreciation_start_date),
            "expectedEndDate": new_parameters.get('expected_end_date', original_expected_end_date),
            "residualValue": new_parameters.get('residual_value', original_residual_value),
            "accumulatedDepreciationOpeningBalance": new_parameters.get(
                'accumulated_depreciation_opening_balance',
                original_accumulated_depreciation_opening_balance
            ),
        },
        "oldCalculation": old_calculation,
        "newCalculation": new_calculation,
        "differences": {
            "depreciableAmount": new_calculation["depreciableAmount"] - old_calculation["depreciableAmount"],
            "annualDepreciation": new_calculation.get("annualDepreciation", Decimal('0.00')) -
                                 old_calculation.get("annualDepreciation", Decimal('0.00')),
            "dailyDepreciation": new_calculation.get("dailyDepreciation", Decimal('0.00')) -
                                old_calculation.get("dailyDepreciation", Decimal('0.00')),
            "elapsedDays": new_calculation.get("elapsedDays", 0) - old_calculation.get("elapsedDays", 0),
            "periodDepreciation": new_calculation.get("periodDepreciation", Decimal('0.00')) -
                                 old_calculation.get("periodDepreciation", Decimal('0.00')),
            "accumulatedDepreciation": new_calculation.get("accumulatedDepreciation", Decimal('0.00')) -
                                      old_calculation.get("accumulatedDepreciation", Decimal('0.00')),
            "netBookValue": new_calculation.get("netBookValue", Decimal('0.00')) -
                           old_calculation.get("netBookValue", Decimal('0.00')),
        }
    }
    
    return comparison


def calculate_net_book_value(asset:Asset, as_of_date=None):
    """
    Calculate the Net Book Value (NBV) for an asset.
    
    NBV = Asset Cost - Total Depreciation Till Date
    With residual value protection: NBV = max(Asset Cost - Total Depreciation, Residual Value)
    
    Args:
        asset: The asset object
        as_of_date: Date for which to calculate NBV (defaults to today)
    
    Returns:
        dict: Dictionary containing NBV calculation results
    """
    # Set default as_of_date to today if not provided
    if as_of_date is None:
        as_of_date = date.today()
    
    # Calculate depreciation up to the as_of_date
    depreciation_result = calculate_depreciation_for_date(asset, as_of_date)
    
    # Extract the required values
    asset_cost = depreciation_result.get("assetCost", Decimal('0.00'))
    total_depreciation = depreciation_result.get("accumulatedDepreciation", Decimal('0.00'))
    calculated_nbv = depreciation_result.get("netBookValue", Decimal('0.00'))

    # Get effective residual value
    residual_value = CategoryDepreciationService.get_effective_residual_value(asset)
    
    # Apply residual value protection
    residual_value_reached = False
    if calculated_nbv <= residual_value:
        net_book_value = residual_value
        residual_value_reached = True
        
        # Log when an asset reaches its residual value
        logger.info(f"Asset {asset.asset_name} (ID: {asset}) has reached its residual value of {residual_value} as of {as_of_date}")
    else:
        net_book_value = calculated_nbv
    
    # Create NBV calculation result
    result = {
        "assetId": str(asset.id),
        "assetName": asset.asset_name,
        "assetCost": asset_cost,
        "totalDepreciation": total_depreciation,
        "calculatedNBV": calculated_nbv,
        "residualValue": residual_value,
        "netBookValue": net_book_value,
        "residualValueReached": residual_value_reached,
        "calculationDate": datetime.now(),
        "asOfDate": as_of_date
    }
    
    return result


def _as_date(v):
    if v is None:
        return None
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except Exception:
        return None

def _to_decimal(v, default=Decimal('0.00')):
    if v is None:
        return default
    if isinstance(v, Decimal):
        return v
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError):
        return default


def _as_datetime(v):
    """
    Normalize input to datetime. Accepts datetime, date or ISO string.
    Returns a datetime object or None.
    """
    if v is None:
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        # convert date to datetime at midnight
        return datetime(v.year, v.month, v.day)
    try:
        # accept ISO formatted strings
        return datetime.fromisoformat(str(v))
    except Exception:
        return None

def store_nbv_history(asset:Asset, nbv_data, user=None):
    """
    Store NBVHistory for asset/as_of_date.

    Rules:
    - Get the most recent NBVHistory row for this asset.
    - Only create a new row when:
        * net_book_value DOES NOT match previous.net_book_value, AND
        * (previous_total_depreciation - current_total_depreciation) > 0
    - If there is no previous history for this asset, always create.
    """
    
    # Determine as_of_date
    as_of = (
        nbv_data.get("asOfDate")
        or nbv_data.get("as_of_date")
        or nbv_data.get("reportDate")
        or date.today()
    )
    as_of_date = _as_date(as_of) or date.today()

    # Normalize current values
    curr_asset_cost = _to_decimal(
        nbv_data.get("assetCost") or nbv_data.get("asset_cost")
    )
    curr_total_dep = _to_decimal(
        nbv_data.get("totalDepreciation")
        or nbv_data.get("accumulatedDepreciation")
        or nbv_data.get("accumulated_depreciation")
    )
    curr_residual = _to_decimal(
        nbv_data.get("residualValue") or nbv_data.get("residual_value"),
        Decimal("0.00"),
    )
    curr_nbv = _to_decimal(
        nbv_data.get("netBookValue")
        or nbv_data.get("net_book_value")
        or nbv_data.get("nbv"),
        Decimal("0.00"),
    )

    # Get most recent history row for this asset
    prev_history = (
        NBVHistory.objects.filter(asset=asset)
        .order_by("-calculation_date", "-created_at")
        .first()
    )


    if prev_history:
        prev_total_dep = _to_decimal(prev_history.total_depreciation)
        prev_nbv = _to_decimal(prev_history.net_book_value)

        total_dep_diff = (prev_total_dep - curr_total_dep).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
        total_nbv_diff = (curr_nbv - prev_nbv).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
        
        if (total_dep_diff == Decimal("0.00")) and (total_nbv_diff == Decimal("0.00")):
            # Do NOT create a new history row
            return None
    with transaction.atomic():
        history = NBVHistory.objects.create(
            asset=asset,
            calculation_date=nbv_data.get('calculationDate', datetime.now()),
            as_of_date=nbv_data.get('asOfDate', date.today()),
            asset_cost=nbv_data.get('assetCost', Decimal('0.00')),
            total_depreciation=nbv_data.get('totalDepreciation', Decimal('0.00')),
            residual_value=nbv_data.get('residualValue', Decimal('0.00')),
            residual_value_reached=nbv_data.get('residualValueReached', False),
            net_book_value=nbv_data.get('netBookValue', Decimal('0.00')),
            created_by=user
        )
        asset.current_value = history.net_book_value
        asset.save()

    
    return history


def generate_nbv_projection(asset:Asset, interval='monthly', start_date=None, end_date=None):
    """
    Generate a projection of an asset's NBV over its useful life.
    
    Args:
        asset: The asset object
        interval: Interval for projection points ('monthly', 'quarterly', 'yearly')
        start_date: Start date for projection (defaults to today)
        end_date: End date for projection (defaults to expected_end_date)
    
    Returns:
        dict: Dictionary containing projection results
    """
    fin:AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None

    if start_date is None:
        start_date = date.today()

    effective_start_date = None
    if fin and getattr(fin, 'depreciation_start_date', None) is not None:
        effective_start_date = fin.depreciation_start_date
    elif getattr(asset, 'created_at', None) is not None:
        effective_start_date = asset.created_at.date() if isinstance(asset.created_at, datetime) else asset.created_at

    if effective_start_date is not None:
        start_date = max(start_date, effective_start_date)

    # Set default end_date to expected_end_date if not provided
    if end_date is None:
        end_date = CategoryDepreciationService.get_effective_expected_end_date(asset)
        if end_date is None:
            if fin and getattr(fin, 'expected_end_date', None):
                end_date = fin.expected_end_date
            elif fin and getattr(fin, 'expected_date', None):
                end_date = fin.expected_date
            else:
                # If no expected_end_date, calculate when asset will reach residual value
                purchase_value = asset.purchase_value or Decimal('0.00')
                residual_value = fin.residual_value if fin and getattr(fin, 'residual_value', None) is not None else Decimal('0.00')
                depreciable_amount = purchase_value - residual_value

                # Get annual depreciation
                annual_depreciation = Decimal('0.00')
                if fin and getattr(fin, 'depreciation_rate', None) is not None:
                    annual_depreciation = depreciable_amount * (fin.depreciation_rate / Decimal('100.00'))
                elif getattr(asset, 'depreciation_rate', None) is not None:
                    annual_depreciation = depreciable_amount * (asset.depreciation_rate / Decimal('100.00'))

                # Calculate years to reach residual value
                if annual_depreciation > Decimal('0.00') and start_date is not None:
                    years_to_residual = depreciable_amount / annual_depreciation
                    years_to_residual = int(years_to_residual) + 1
                    end_date = start_date + relativedelta(years=years_to_residual)
                else:
                    # If no depreciation, set end_date to 10 years from start_date
                    end_date = start_date + relativedelta(years=10)

    # Ensure start_date is not before the effective depreciation start date
    if effective_start_date is not None:
        start_date = max(start_date, effective_start_date)
    
    # Generate dates based on interval
    projection_dates = []
    current_date = start_date
    
    interval_map = {
        "monthly": relativedelta(months=1),
        "quarterly": relativedelta(months=3),
        "yearly": relativedelta(years=1),
    }

    delta = interval_map.get(interval)
    if not delta:
        raise ValueError("Interval must be 'monthly', 'quarterly', or 'yearly'")

    while current_date <= end_date:
        projection_dates.append(current_date)
        current_date += delta
    
    # Calculate NBV for each projection date
    projection_results = []
    residual_value_reached_date = None
    
    for projection_date in projection_dates:
        # Calculate NBV for the projection date
        nbv_result = calculate_net_book_value(asset, projection_date)
        
        # Check if residual value is reached
        if nbv_result.get("residualValueReached", False) and residual_value_reached_date is None:
            residual_value_reached_date = projection_date
        
        # Add to projection results
        projection_results.append({
            "date": projection_date,
            "assetCost": nbv_result["assetCost"],
            "totalDepreciation": nbv_result["totalDepreciation"],
            "netBookValue": nbv_result["netBookValue"],
            "residualValueReached": nbv_result.get("residualValueReached", False)
        })
    
    # Create projection result
    result = {
        "assetId": str(asset.id),
        "assetName": asset.asset_name,
        "interval": interval,
        "startDate": start_date,
        "endDate": end_date,
        "residualValue": fin.residual_value or Decimal('0.00'),
        "residualValueReachedDate": residual_value_reached_date,
        "projectionPoints": projection_results,
        "calculationDate": datetime.now()
    }
    
    return result


def compare_actual_vs_projected_nbv(asset:Asset, projection_date=None, as_of_date=None):
    """
    Compare actual NBV against projected NBV for an asset.
    
    Args:
        asset_id: UUID of the asset
        projection_date: Date when the projection was made (defaults to earliest NBV history date)
        as_of_date: Date for comparison (defaults to today)
    
    Returns:
        dict: Dictionary containing comparison results
    """
    # Set default as_of_date to today if not provided
    if as_of_date is None:
        as_of_date = date.today()
    
    # Get actual NBV history
    actual_nbv_history = NBVHistory.objects.filter(
        asset=asset,
        as_of_date__lte=as_of_date
    ).order_by('as_of_date')
    
    if not actual_nbv_history.exists():
        raise ValueError(_("No NBV history found for this asset"))
    
    # If projection_date is not provided, use the earliest NBV history date
    if projection_date is None:
        projection_date = actual_nbv_history.first().as_of_date
    
    # Get asset parameters as of projection_date
    # We need to find the closest parameter history before or at projection_date
    parameter_history = asset.depreciation_parameters_history.filter(
        created_at__date__lte=projection_date
    ).order_by('-created_at').first()

    financial_info: AssetFinancialInfo = getattr(asset, 'financial_info', None)
    
    # If no parameter history found, use current parameters
    if parameter_history:
        projection_parameters = {
            'depreciation_rate': parameter_history.depreciation_rate,
            'depreciation_start_date': parameter_history.depreciation_start_date,
            'expected_end_date': parameter_history.expected_end_date,
            'residual_value': parameter_history.residual_value,
            'accumulated_depreciation_opening_balance': parameter_history.accumulated_depreciation_opening_balance
        }
    else:
        projection_parameters = {
            'depreciation_rate': financial_info.depreciation_rate,
            'depreciation_start_date': financial_info.depreciation_start_date,
            'expected_end_date': financial_info.expected_end_date,
            'residual_value': financial_info.residual_value,
            'accumulated_depreciation_opening_balance': asset.accumulated_depreciation_opening_balance
        }
    
    # Generate projection using parameters as of projection_date
    # We'll generate monthly projections from projection_date to as_of_date
    projection_results = []
    
    # Store original parameters
    original_depreciation_rate = financial_info.depreciation_rate
    original_depreciation_start_date = financial_info.depreciation_start_date
    original_expected_end_date = financial_info.expected_end_date
    original_residual_value = financial_info.residual_value
    original_accumulated_depreciation_opening_balance = asset.accumulated_depreciation_opening_balance
    
    try:
        # Temporarily set asset parameters to projection parameters
        financial_info.depreciation_rate = projection_parameters.get('depreciation_rate', original_depreciation_rate)
        financial_info.depreciation_start_date = projection_parameters.get('depreciation_start_date', original_depreciation_start_date)
        financial_info.expected_end_date = projection_parameters.get('expected_end_date', original_expected_end_date)
        financial_info.residual_value = projection_parameters.get('residual_value', original_residual_value)
        asset.accumulated_depreciation_opening_balance = projection_parameters.get(
            'accumulated_depreciation_opening_balance',
            original_accumulated_depreciation_opening_balance
        )
        
        # Generate monthly projection dates from projection_date to as_of_date
        projection_dates = []
        current_date = projection_date
        
        while current_date <= as_of_date:
            projection_dates.append(current_date)
            current_date += relativedelta(months=1)
        
        # Calculate projected NBV for each date
        for proj_date in projection_dates:
            # Calculate NBV for the projection date
            nbv_result = calculate_net_book_value(asset, proj_date)
            
            # Add to projection results
            projection_results.append({
                "date": proj_date,
                "projectedNBV": nbv_result["netBookValue"]
            })
    finally:
        # Restore original parameters
        financial_info.depreciation_rate = original_depreciation_rate
        financial_info.depreciation_start_date = original_depreciation_start_date
        financial_info.expected_end_date = original_expected_end_date
        financial_info.residual_value = original_residual_value
        asset.accumulated_depreciation_opening_balance = original_accumulated_depreciation_opening_balance
    
    # Prepare actual NBV data for comparison
    actual_nbv_data = []
    for history in actual_nbv_history:
        actual_nbv_data.append({
            "date": history.as_of_date,
            "actualNBV": history.net_book_value
        })
    
    # Merge actual and projected data for comparison
    comparison_data = []
    all_dates = sorted(set([item["date"] for item in projection_results + actual_nbv_data]))
    
    for comp_date in all_dates:
        # Find projected NBV for this date
        projected_nbv = next((item["projectedNBV"] for item in projection_results if item["date"] == comp_date), None)
        
        # Find actual NBV for this date
        actual_nbv = next((item["actualNBV"] for item in actual_nbv_data if item["date"] == comp_date), None)
        
        # Calculate variance if both values exist
        variance = None
        variance_percentage = None
        
        if projected_nbv is not None and actual_nbv is not None:
            variance = actual_nbv - projected_nbv
            if projected_nbv > Decimal('0.00'):
                variance_percentage = (variance / projected_nbv) * Decimal('100.00')
        
        # Add to comparison data
        comparison_data.append({
            "date": comp_date,
            "projectedNBV": projected_nbv,
            "actualNBV": actual_nbv,
            "variance": variance,
            "variancePercentage": variance_percentage
        })
    
    # Analyze variances to suggest possible reasons
    variance_analysis = []
    
    # Check for significant variances (more than 5%)
    significant_variances = [item for item in comparison_data if item["variancePercentage"] is not None and abs(item["variancePercentage"]) > Decimal('5.00')]
    
    if significant_variances:
        # Check if variances are consistently positive or negative
        positive_variances = [item for item in significant_variances if item["variance"] > Decimal('0.00')]
        negative_variances = [item for item in significant_variances if item["variance"] < Decimal('0.00')]
        
        if len(positive_variances) > len(negative_variances) * 2:
            # Mostly positive variances
            variance_analysis.append(_("Actual NBV is consistently higher than projected. This could indicate:"))
            variance_analysis.append(_("- Depreciation rate may be lower than initially projected"))
            variance_analysis.append(_("- Asset value may have been reassessed upward"))
            variance_analysis.append(_("- Accumulated depreciation opening balance may have been adjusted"))
        elif len(negative_variances) > len(positive_variances) * 2:
            # Mostly negative variances
            variance_analysis.append(_("Actual NBV is consistently lower than projected. This could indicate:"))
            variance_analysis.append(_("- Depreciation rate may be higher than initially projected"))
            variance_analysis.append(_("- Asset value may have been reassessed downward"))
            variance_analysis.append(_("- Additional depreciation may have been applied"))
        else:
            # Mixed variances
            variance_analysis.append(_("Variances between actual and projected NBV are mixed. This could indicate:"))
            variance_analysis.append(_("- Multiple parameter changes over time"))
            variance_analysis.append(_("- Irregular depreciation adjustments"))
            variance_analysis.append(_("- Changes in asset utilization or condition"))
    else:
        variance_analysis.append(_("No significant variances between actual and projected NBV."))
    
    # Create comparison result
    result = {
        "assetId": str(asset.id),
        "assetName": asset.asset_name,
        "projectionDate": projection_date,
        "asOfDate": as_of_date,
        "projectionParameters": {
            "depreciationRate": projection_parameters.get('depreciation_rate'),
            "depreciationStartDate": projection_parameters.get('depreciation_start_date'),
            "expectedEndDate": projection_parameters.get('expected_end_date'),
            "residualValue": projection_parameters.get('residual_value'),
            "accumulatedDepreciationOpeningBalance": projection_parameters.get('accumulated_depreciation_opening_balance')
        },
        "currentParameters": {
            "depreciationRate": financial_info.depreciation_rate,
            "depreciationStartDate": financial_info.depreciation_start_date,
            "expectedEndDate": financial_info.expected_end_date,
            "residualValue": financial_info.residual_value,
            "accumulatedDepreciationOpeningBalance": asset.accumulated_depreciation_opening_balance
        },
        "comparisonData": comparison_data,
        "varianceAnalysis": variance_analysis,
        "calculationDate": datetime.now()
    }
    
    return result


def get_all_assets_nbv_pandas(as_of_date=None):
    """
    Get asset_id and NBV for all active assets using pandas vectorization.
    
    This function uses a single database query and vectorized pandas operations
    to efficiently calculate NBV for all assets, eliminating N+1 queries.
    
    Performance: Single query + vectorized calculations vs. N individual queries
    
    Args:
        as_of_date: Date for the calculation (defaults to today)
    
    Returns:
        list: List of dictionaries with 'assetId' and 'nbv' for each asset
        
    """
    if as_of_date is None:
        as_of_date = date.today()
    
    try:
        # Single database query with select_related for all assets + relationships
        assets_data = Asset.objects.filter(
        ).select_related(
            'financial_info',
            'asset_category'
        ).values(
            'id',
            'name',
            'purchase_value',
            'depreciation_start_date',
            'depreciation_rate',
            'expected_end_date',
            'financial_info__residual_value',
            'financial_info__accumulated_depreciation_opening_balance',
            'asset_category__depreciation_method'
        )
        
        if not assets_data.exists():
            return []
        
        # Convert to DataFrame for vectorized operations
        df = pd.DataFrame(list(assets_data))
        
        if df.empty:
            return []
        
        # Rename columns for clarity
        df.columns = [
            'asset_id', 'name', 'cost', 'start_date', 'rate', 
            'end_date', 'residual_value', 'accumulated_depreciation_opening', 'method'
        ]
        
        # Convert Decimal to float for pandas operations
        df['cost'] = df['cost'].astype(float)
        df['residual_value'] = df['residual_value'].fillna(0).astype(float)
        df['accumulated_depreciation_opening'] = df['accumulated_depreciation_opening'].fillna(0).astype(float)
        df['rate'] = df['rate'].astype(float)
        
        # Convert dates
        df['start_date'] = pd.to_datetime(df['start_date']).dt.date
        df['end_date'] = pd.to_datetime(df['end_date']).dt.date
        
        # Vectorized calculation: Depreciable amount
        df['depreciable_amount'] = np.maximum(df['cost'] - df['residual_value'], 0)
        
        # Vectorized calculation: Annual depreciation
        df['annual_depreciation'] = (df['depreciable_amount'] * df['rate']) / 100
        
        # Vectorized calculation: Daily depreciation rate
        df['daily_depreciation_rate'] = df['annual_depreciation'] / 365
        
        # Vectorized calculation: Elapsed days
        df['elapsed_days'] = (as_of_date - df['start_date']).dt.days
        
        # Clamp elapsed days to not exceed total years in months
        total_days_in_service = (df['end_date'] - df['start_date']).dt.days
        df['elapsed_days'] = np.minimum(df['elapsed_days'], total_days_in_service)
        df['elapsed_days'] = np.maximum(df['elapsed_days'], 0)
        
        # Vectorized calculation: Total depreciation to date
        df['total_depreciation_to_date'] = df['accumulated_depreciation_opening'] + (df['daily_depreciation_rate'] * df['elapsed_days'])
        
        # Apply maximum depreciation cap
        df['total_depreciation'] = np.minimum(df['total_depreciation_to_date'], df['depreciable_amount'])
        
        # Vectorized calculation: Net Book Value
        df['nbv'] = df['cost'] - df['total_depreciation']
        
        # Ensure NBV doesn't go below residual value
        df['nbv'] = np.maximum(df['nbv'], df['residual_value'])
        
        # Round to 2 decimal places
        df['nbv'] = df['nbv'].round(2)
        
        # Prepare result
        result = df[['asset_id', 'nbv']].rename(columns={'asset_id': 'assetId'}).to_dict('records')
        
        # Convert UUIDs to strings
        for item in result:
            item['assetId'] = str(item['assetId'])
            item['nbv'] = float(item['nbv'])
        
        return result
    
    except Exception as e:
        logger.error(f"Error calculating all assets NBV with pandas: {str(e)}")
        raise ValueError(f"Error calculating NBV for all assets: {str(e)}")

def calculate_single_asset_nbv_optimized(asset:Asset, as_of_date=None):
    """
    Optimized + fully aligned NBV calculation.
    Matches calculate_net_book_value results exactly.
    """
    if as_of_date is None:
        as_of_date = date.today()

    try:

        fin = asset.financial_info if hasattr(asset, 'financial_info') else None

        asset_cost = asset.purchase_value or Decimal('0.00')

        residual_value = CategoryDepreciationService.get_effective_residual_value(asset)
        depreciation_rate = CategoryDepreciationService.get_effective_depreciation_rate(asset)

        depreciation_start_date = None
        expected_end_date = None

        if fin and getattr(fin, 'depreciation_start_date', None) is not None:
            depreciation_start_date = fin.depreciation_start_date
        elif getattr(asset, 'created_at', None) is not None:
            depreciation_start_date = asset.created_at.date() if isinstance(asset.created_at, datetime) else asset.created_at

        if fin and getattr(fin, 'expected_end_date', None) is not None:
            expected_end_date = fin.expected_end_date
        elif fin and getattr(fin, 'expected_date', None) is not None:
            expected_end_date = fin.expected_date
        else:
            expected_end_date = CategoryDepreciationService.get_effective_expected_end_date(asset)

        if depreciation_start_date is None:
            raise ValueError(_("Depreciation start date is not set for this asset and asset creation date cannot be determined"))

        if depreciation_rate is None:
            raise ValueError(_("Depreciation rate is not set for this asset or its category"))

        accumulated_opening = asset.accumulated_depreciation_opening_balance or Decimal('0.00')

        # If before depreciation start
        if as_of_date < depreciation_start_date:
            nbv = asset_cost - accumulated_opening
            nbv = max(nbv, residual_value)

            return {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "assetCost": asset_cost,
                "totalDepreciation": accumulated_opening,
                "calculatedNBV": asset_cost - accumulated_opening,
                "netBookValue": nbv,
                "residualValue": residual_value,
                "residualValueReached": nbv == residual_value,
                "asOfDate": as_of_date,
                "calculationDate": datetime.now()
            }

        # Depreciable amount
        depreciable_amount = max(asset_cost - residual_value, Decimal('0.00'))

        annual_depreciation = (
            depreciable_amount * depreciation_rate / Decimal('100.00')
            if depreciation_rate > 0 else Decimal('0.00')
        )

        daily_depreciation = annual_depreciation / Decimal('365.00')

        elapsed_days = (as_of_date - depreciation_start_date).days
        elapsed_days = max(elapsed_days, 0)

        if expected_end_date and expected_end_date > depreciation_start_date:
            max_days = (expected_end_date - depreciation_start_date).days
            elapsed_days = min(elapsed_days, max_days)

        period_depreciation = daily_depreciation * Decimal(str(elapsed_days))

        max_depreciation = asset_cost - residual_value - accumulated_opening
        if period_depreciation > max_depreciation and max_depreciation > 0:
            period_depreciation = max_depreciation

        total_depreciation = accumulated_opening + period_depreciation
        total_depreciation = max(total_depreciation, Decimal('0.00'))

        calculated_nbv = asset_cost - total_depreciation

        if calculated_nbv <= residual_value:
            net_book_value = residual_value
            residual_value_reached = True
        else:
            net_book_value = calculated_nbv
            residual_value_reached = False

        return {
            "assetId": str(asset.id),
            "assetName": asset.asset_name,
            "assetCost": asset_cost,
            "totalDepreciation": total_depreciation,
            "calculatedNBV": calculated_nbv,
            "netBookValue": net_book_value,
            "residualValue": residual_value,
            "residualValueReached": residual_value_reached,
            "asOfDate": as_of_date,
            "calculationDate": datetime.now()
        }

    except Exception as e:
        logger.error(f"Error in optimized NBV calculation for asset {asset}: {str(e)}")
        raise ValueError(f"Error calculating NBV for asset {asset}: {str(e)}")