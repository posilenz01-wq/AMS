"""
Service module for category-based depreciation management.
"""
from datetime import datetime
from decimal import Decimal
from django.db.models import Count, Q, Value
from dateutil.relativedelta import relativedelta
from django.core.exceptions import ObjectDoesNotExist
from apps.assets.models import Asset
from django.utils.translation import gettext_lazy as _
from apps.assets.categories.models import AssetCategory
from apps.assets.financial_info.models import AssetFinancialInfo

class CategoryDepreciationService:
    """
    Service for managing category-based depreciation parameters with asset-level precedence.
    """
    
    @classmethod
    def get_effective_depreciation_rate(cls, asset:Asset):
        """
        Get the effective depreciation rate for an asset.
        Asset-level rate takes precedence over category default.
        
        Args:
            asset: Asset instance
            
        Returns:
            Decimal: Effective depreciation rate
        """
        # Asset-level rate has highest precedence
        fin: AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None

        if fin and getattr(fin, 'depreciation_rate', None) is not None:
            return fin.depreciation_rate
        
        # Fall back to category default
        if asset.asset_category and asset.asset_category.default_depreciation_rate is not None:
            return asset.asset_category.default_depreciation_rate
        
        # No depreciation rate defined
        return None
    
    @classmethod
    def get_effective_residual_value(cls, asset:Asset):
        """
        Get the effective residual value for an asset.
        Asset-level value takes precedence over category default.
        
        Args:
            asset: Asset instance
            
        Returns:
            Decimal: Effective residual value
        """
        fin = asset.financial_info if hasattr(asset, 'financial_info') else None

        # Asset-level residual value has highest precedence
        if fin and getattr(fin, 'residual_value', None) is not None:
            return fin.residual_value
        
        # Fall back to category default percentage
        if (asset.asset_category and 
            asset.asset_category.default_residual_value_percentage is not None and
            asset.purchase_value is not None):
            percentage = asset.asset_category.default_residual_value_percentage
            return asset.purchase_value * (percentage / Decimal('100.00'))
        
        # Default to 0 if no residual value is set
        return Decimal('0.00')
    
    @classmethod
    def get_effective_expected_end_date(cls, asset:Asset):
        """
        Get the effective expected end date for an asset.
        Asset-level date takes precedence over category-calculated date.
        
        Args:
            asset: Asset instance
            
        Returns:
            date: Effective expected end date or None
        """
        # Asset-level expected end date has highest precedence
        fin: AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None

        if fin and fin.expected_end_date is not None:
            return fin.expected_end_date

        if fin and getattr(fin, 'expected_date', None) is not None:
            return fin.expected_date

        # Determine start date (prefer financial-info start date, then asset creation date)
        start_date = None
        if fin and getattr(fin, 'depreciation_start_date', None) is not None:
            start_date = fin.depreciation_start_date
        elif getattr(asset, 'created_at', None) is not None:
            start_date = asset.created_at.date() if isinstance(asset.created_at, datetime) else asset.created_at

        # Calculate from category default useful life
        if (asset.asset_category and 
            asset.asset_category.default_useful_life_years is not None and
            start_date is not None):
            useful_life_years = asset.asset_category.default_useful_life_years
            return start_date + relativedelta(years=useful_life_years)
        
        # No expected end date available
        return None
    
    @classmethod
    def apply_category_defaults_to_asset(cls, asset:Asset, override_existing=False, raise_exception=False)-> tuple[bool, AssetFinancialInfo]:
        """
        Apply category default depreciation parameters to an asset.
        
        Args:
            asset: Asset instance
            override_existing: If True, override existing asset-level parameters
            raise_exception: If True, raise exceptions on errors
            
        Returns:
            tuple: (applied: bool, financial_info: AssetFinancialInfo)
        """
        applied = False
        try:

            if not asset.asset_category:
                raise ObjectDoesNotExist(_("Asset does not have a category assigned."))
            
            financial_info: AssetFinancialInfo = getattr(asset, 'financial_info', None)
            if not financial_info:
                raise ObjectDoesNotExist(_("Asset does not have associated financial information."))

            category: AssetCategory = asset.asset_category
            
            # Apply depreciation rate
            if (category.default_depreciation_rate is not None and 
                (financial_info.depreciation_rate is None or override_existing)):
                financial_info.depreciation_rate = category.default_depreciation_rate
                applied = True
            
            # Apply residual value (as percentage of purchase value)
            if (category.default_residual_value_percentage is not None and 
                asset.purchase_value is not None and
                (financial_info.residual_value is None or override_existing)):
                residual_value = asset.purchase_value * (category.default_residual_value_percentage / Decimal('100.00'))
                financial_info.residual_value = residual_value
                applied = True
            
            # Apply expected end date (based on useful life)
            if (category.default_useful_life_years is not None and 
                financial_info.depreciation_start_date is not None and
                (financial_info.expected_end_date is None or override_existing)):
                expected_end_date = (
                        financial_info.depreciation_start_date
                        + relativedelta(years=category.default_useful_life_years)
                    )
                financial_info.expected_end_date = expected_end_date
                applied = True

            return applied, financial_info
        except Exception as e:
            if raise_exception:
                raise e
            return False, None
    
    @classmethod
    def bulk_apply_category_defaults(cls, assets:list[Asset], override_existing=False):
        """
        Apply category defaults to multiple assets.
        
        Args:
            assets: List of Asset instances (make sure select_related('financial_info', 'asset_category') is used for efficiency)
            override_existing: If True, override existing asset-level parameters
            
        Returns:
            dict: Summary of applied changes
        """
        results = {
            "total_assets": len(assets),
            "updated_assets": 0,
            "skipped_assets": 0,
            "errors": [],
            "details": []
        }

        updated_financial_infos = []
        
        for asset in assets:
            # Apply category defaults
            applied, financial_info = cls.apply_category_defaults_to_asset(asset, override_existing)
            
            if applied:
                updated_financial_infos.append(financial_info)
                results["updated_assets"] += 1
            else:
                results["skipped_assets"] += 1

        if updated_financial_infos:
            AssetFinancialInfo.objects.bulk_update(updated_financial_infos, ['depreciation_rate', 'residual_value', 'expected_end_date'], batch_size=1000)
        
        return results
    
    @classmethod
    def get_category_depreciation_summary(cls, category: AssetCategory | str):
        """
        Get a summary of depreciation parameters for a category and its assets.

        Args:
            category: AssetCategory instance or primary key.

        Returns:
            dict: Summary of category depreciation configuration.
        """
        if not isinstance(category, AssetCategory):
            category = AssetCategory.objects.get(pk=category)

        assets = Asset.objects.filter(asset_category=category, is_disposed=False)

        default_rate = category.default_depreciation_rate

        summary = assets.aggregate(
            total_assets=Count("id"),
            assets_using_category_rate=Count(
                "id",
                filter=Q(
                    financial_info__depreciation_rate=default_rate
                ),
            ),
            assets_with_custom_rate=Count(
                "id",
                filter=Q(financial_info__depreciation_rate__isnull=False) & ~Q(
                    financial_info__depreciation_rate=default_rate
                ),
            ),
            assets_without_rate=Count(
                "id",
                filter=Q(financial_info__depreciation_rate__isnull=True),
            ),
        )

        return {
            "category": {
                "id": str(category.id),
                "name": category.name,
                "default_depreciation_rate": category.default_depreciation_rate,
                "default_useful_life_years": category.default_useful_life_years,
                "default_residual_value_percentage": category.default_residual_value_percentage,
            },
            "assets_summary": {
                "total_assets": summary["total_assets"],
                "assets_using_category_rate": summary["assets_using_category_rate"],
                "assets_with_custom_rate": summary["assets_with_custom_rate"],
                "assets_without_rate": summary["assets_without_rate"],
            },
            "hint": _("Inactive or disposed assets are excluded from this summary.")
        }
    
    @classmethod
    def preview_category_defaults_application(cls, category:AssetCategory|str, asset_ids=None):
        """
        Preview what would happen if category defaults were applied to assets.
        
        Args:
            category: AssetCategory instance or ID
            asset_ids: Optional list of specific asset IDs (defaults to all assets in category)
            
        Returns:
            dict: Preview of changes that would be applied
        """
        
        if not isinstance(category, AssetCategory):
            category = AssetCategory.objects.get(pk=category)
        
        # Get assets to preview
        if asset_ids:
            assets = Asset.objects.filter(pk__in=asset_ids, asset_category=category)
        else:
            assets = Asset.objects.filter(asset_category=category)
        
        preview_results = []
        
        for asset in assets:
            financial_info:AssetFinancialInfo = getattr(asset, 'financial_info', None)
            current_params = {
                "depreciation_rate": financial_info.depreciation_rate,
                "residual_value": financial_info.residual_value,
                "expected_end_date": financial_info.expected_end_date
            }
            
            # Calculate what would be applied
            new_params = {}
            
            # Depreciation rate
            if category.default_depreciation_rate is not None:
                if financial_info.depreciation_rate is None:
                    new_params["depreciation_rate"] = category.default_depreciation_rate
            
            # Residual value
            if (category.default_residual_value_percentage is not None and 
                asset.purchase_value is not None):
                if financial_info.residual_value is None:
                    new_residual_value = asset.purchase_value * (category.default_residual_value_percentage / Decimal('100.00'))
                    new_params["residual_value"] = new_residual_value
            
            # Expected end date
            if (category.default_useful_life_years is not None and 
                financial_info.depreciation_start_date is not None):
                if financial_info.expected_end_date is None:
                    new_expected_end_date = financial_info.depreciation_start_date.replace(
                        year=financial_info.depreciation_start_date.year + category.default_useful_life_years
                    )
                    new_params["expected_end_date"] = new_expected_end_date
            
            preview_results.append({
                "asset_id": str(asset.id),
                "asset_tag": asset.asset_tag,
                "asset_name": asset.asset_name,
                "current_parameters": current_params,
                "new_parameters": new_params,
                "will_be_updated": bool(new_params)
            })
        
        return {
            "category": {
                "id": str(category.id),
                "name": category.name,
                "default_depreciation_rate": category.default_depreciation_rate,
                "default_useful_life_years": category.default_useful_life_years,
                "default_residual_value_percentage": category.default_residual_value_percentage
            },
            "preview": preview_results,
            "summary": {
                "total_assets": len(preview_results),
                "assets_to_update": len([r for r in preview_results if r["will_be_updated"]]),
                "assets_no_change": len([r for r in preview_results if not r["will_be_updated"]])
            }
        }