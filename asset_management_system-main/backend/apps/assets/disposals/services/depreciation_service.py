"""
Service for calculating depreciation values for asset disposals.
"""

import logging
from decimal import Decimal
from datetime import date
from django.utils import timezone

from apps.assets.models import Asset
from apps.assets.depreciations.services.calculation_service import calculate_net_book_value
from apps.assets.disposals.models import AssetDisposalRequestDetail

logger = logging.getLogger(__name__)


class DisposalDepreciationService:
    """
    Service for calculating depreciation values for asset disposals.
    """

    @staticmethod
    def calculate_depreciation_value(asset:Asset|str, disposal_date=None):
        """
        Calculate the depreciation value for an asset as of the disposal date.
        
        Args:
            asset: The asset object or its ID
            disposal_date: The date of disposal (default: today)
            
        Returns:
            Decimal: The calculated depreciation value
        """
        try:
            # Set default disposal date if not provided
            if not disposal_date:
                disposal_date = date.today()

            if not isinstance(asset, Asset):
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset)
            
            # Calculate NBV as of the disposal date
            nbv_result = calculate_net_book_value(asset, disposal_date)
            
            # The depreciation value is the total depreciation amount
            depreciation_value = nbv_result.get("totalDepreciation", Decimal('0.00'))
            
            logger.info(f"Calculated depreciation value for asset {asset.id} as of {disposal_date}: {depreciation_value}")
            return depreciation_value
            
        except Exception as e:
            logger.error(f"Error calculating depreciation value for asset {asset}: {str(e)}")
            return Decimal('0.00')
    
    @staticmethod
    def update_disposal_depreciation_value(disposal_detail:AssetDisposalRequestDetail|str):
        """
        Update the calculated depreciation value for a disposal detail.
        
        Args:
            disposal_detail: The disposal detail instance or its ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get the disposal detail
            if not isinstance(disposal_detail, AssetDisposalRequestDetail):
                disposal_detail = AssetDisposalRequestDetail.objects.get(id=disposal_detail)
            
            # Calculate the depreciation value
            depreciation_value = DisposalDepreciationService.calculate_depreciation_value(
                disposal_detail.asset, 
                disposal_detail.disposal_date
            )
            
            # Update the disposal detail
            disposal_detail.calculated_depreciation_value = depreciation_value
            disposal_detail.save(update_fields=['calculated_depreciation_value'])
            
            logger.info(f"Updated depreciation value for disposal detail {disposal_detail.id}: {depreciation_value}")
            return True
            
        except AssetDisposalRequestDetail.DoesNotExist:
            logger.error(f"Disposal detail not found with ID: {disposal_detail}")
            return False
        except Exception as e:
            logger.error(f"Error updating depreciation value for disposal detail {disposal_detail}: {str(e)}")
            return False