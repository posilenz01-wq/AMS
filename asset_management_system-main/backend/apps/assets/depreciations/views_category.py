"""
Views for category-based depreciation management.
"""

import logging
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from django.shortcuts import get_object_or_404

from apps.multi_tenancy import transaction

from apps.assets.categories.models import AssetCategory
from apps.assets.categories.serializers import AssetCategoryDepreciationSerializer
from apps.assets.depreciations.services.category_depreciation_service import CategoryDepreciationService
from apps.assets.financial_info.models import AssetFinancialInfo
from decimal import Decimal
logger = logging.getLogger(__name__)


class CategoryDepreciationParametersView(generics.RetrieveUpdateAPIView):
    """
    API view for managing depreciation parameters at the category level.
    
    GET: Retrieve category depreciation parameters
    PUT/PATCH: Update category depreciation parameters
    """
    permission_classes = [IsAuthenticated]
    serializer_class = AssetCategoryDepreciationSerializer
    
    def get_object(self):
        """Get the asset category object."""
        category_id = self.kwargs.get('pk')
        return get_object_or_404(AssetCategory, pk=category_id)
    
    def get(self, request, *args, **kwargs):
        """
        Retrieve category depreciation parameters.
        """
        try:
            category = self.get_object()
            serializer = self.get_serializer(category)
            
            return Response({
                "success": True,
                "message": _("Category depreciation parameters retrieved successfully"),
                "data": serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error retrieving category depreciation parameters: {str(e)}")
            return Response({
                "success": False,
                "message": _("Error retrieving category depreciation parameters"),
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, *args, **kwargs):
        """
        Update category depreciation parameters.
        """
        try:
            category = self.get_object()
            serializer = self.get_serializer(category, data=request.data, partial=True)
            
            if serializer.is_valid():
                # Update the category
                updated_category = serializer.save()
                
                return Response({
                    "success": True,
                    "message": _("Category depreciation parameters updated successfully"),
                    "data": serializer.data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    "success": False,
                    "message": _("Invalid data provided"),
                    "errors": serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Error updating category depreciation parameters: {str(e)}")
            return Response({
                "success": False,
                "message": _("Error updating category depreciation parameters"),
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def category_depreciation_summary(request, category_id):
    """
    Get a summary of depreciation parameters for a category and its assets.
    """
    try:

        category = get_object_or_404(AssetCategory, pk=category_id)

        summary = CategoryDepreciationService.get_category_depreciation_summary(category)
        
        return Response({
            "success": True,
            "message": _("Category depreciation summary retrieved successfully"),
            "data": summary
        }, status=status.HTTP_200_OK)
        
    except ValueError as e:
        return Response({
            "success": False,
            "message": str(e)
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error retrieving category depreciation summary: {str(e)}")
        return Response({
            "success": False,
            "message": _("Error retrieving category depreciation summary"),
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_category_defaults_to_assets(request, category_id):
    """
    Apply category default depreciation parameters to assets.
    
    Request body:
    - asset_ids (optional): List of specific asset IDs to update
    - override_existing (optional): Whether to override existing asset-level parameters
    """
    try:
        asset_ids = request.data.get('asset_ids')
        override_existing = request.data.get('override_existing', False)

        from apps.assets.models import Asset

        category = get_object_or_404(AssetCategory, pk=category_id)
        assets = Asset.objects.filter(id__in=asset_ids).select_related('financial_info', 'asset_category')
        
        with transaction.atomic():
            if asset_ids:
                # Apply to specific assets
                results = CategoryDepreciationService.bulk_apply_category_defaults(
                    list(assets), override_existing
                )
            else:
                category_assets = Asset.objects.filter(asset_category_id=category_id).select_related('financial_info', 'asset_category')
                results = CategoryDepreciationService.bulk_apply_category_defaults(
                    list(category_assets), override_existing
                )
        
        if results['total_assets'] == results['updated_assets']:
            message = _("Category defaults applied successfully to all applicable assets.")
        elif results['updated_assets'] > 0:
            message = _("Category defaults applied successfully to {updated} out of {total} applicable assets. {skipped} assets were skipped due to existing parameters.").format(
                updated=results['updated_assets'],
                total=results['total_assets'],
                skipped=results['skipped_assets']
            )
        else:
            message = _("No assets were updated. All applicable assets already had asset-level parameters or no applicable assets found.")
            
        return Response({
            "success": results['total_assets'] == results['updated_assets'],
            "message": message,
            "data": results
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error applying category defaults: {str(e)}", exc_info=True)
        return Response({
            "success": False,
            "message": _("Error applying category defaults"),
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def preview_category_defaults_application(request, category_id):
    """
    Preview what would happen if category defaults were applied to assets.
    
    Request body:
    - asset_ids (optional): List of specific asset IDs to preview
    """
    try:
        asset_ids = request.data.get('asset_ids')

        category = get_object_or_404(AssetCategory, pk=category_id)
        
        preview = CategoryDepreciationService.preview_category_defaults_application(
            category, asset_ids
        )
        
        return Response({
            "success": True,
            "message": _("Category defaults preview generated successfully"),
            "data": preview
        }, status=status.HTTP_200_OK)
        
    except ValueError as e:
        return Response({
            "success": False,
            "message": str(e)
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error generating category defaults preview: {str(e)}")
        return Response({
            "success": False,
            "message": _("Error generating category defaults preview"),
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def asset_effective_depreciation_parameters(request, asset_id):
    """
    Get the effective depreciation parameters for an asset (considering category defaults).
    """
    try:
        from apps.assets.models import Asset
        asset = get_object_or_404(Asset, pk=asset_id)
        fin = AssetFinancialInfo.objects.filter(asset_id=asset_id).first()
        effective_params = {
            "asset_id": str(asset.id),
            "asset_tag": asset.asset_tag,
            "asset_name": asset.asset_name,
            "category_name": asset.asset_category.name if asset.asset_category else None,
            "effective_depreciation_rate": CategoryDepreciationService.get_effective_depreciation_rate(asset),
            "effective_residual_value": CategoryDepreciationService.get_effective_residual_value(asset),
            "effective_expected_end_date": CategoryDepreciationService.get_effective_expected_end_date(asset),
            "parameter_sources": {
                "depreciation_rate_source": "asset" if fin and fin.depreciation_rate is not None else "category" if (asset.asset_category and asset.asset_category.default_depreciation_rate is not None) else None,
                "residual_value_source": "asset" if fin and fin.residual_value is not None else "category" if (asset.asset_category and asset.asset_category.default_residual_value_percentage is not None) else None,
                "expected_end_date_source": "asset" if fin and fin.expected_end_date is not None else "category" if (asset.asset_category and asset.asset_category.default_useful_life_years is not None) else None
            },
            "category_defaults": {
                "default_depreciation_rate": asset.asset_category.default_depreciation_rate if asset.asset_category else None,
                "default_useful_life_years": asset.asset_category.default_useful_life_years if asset.asset_category else None,
                "default_residual_value_percentage": asset.asset_category.default_residual_value_percentage if asset.asset_category else None
            } if asset.asset_category else None
        }
        
        return Response({
            "success": True,
            "message": _("Effective depreciation parameters retrieved successfully"),
            "data": effective_params
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error retrieving effective depreciation parameters: {str(e)}")
        return Response({
            "success": False,
            "message": _("Error retrieving effective depreciation parameters"),
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)