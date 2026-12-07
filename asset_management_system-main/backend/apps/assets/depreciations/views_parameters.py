"""
Views for asset depreciation parameters management.
"""

import logging
import csv
import io
from rest_framework import viewsets, status, generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from django.http import HttpResponse
from datetime import date
from decimal import Decimal
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationParametersHistory
from apps.assets.depreciations.serializers import (
    AssetDepreciationParametersUpdateSerializer,
    BulkDepreciationParametersUpdateSerializer
)
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.core.pagination import StandardResultsSetPagination
logger = logging.getLogger(__name__)

from apps.assets.depreciations.services.calculation_service import recalculate_depreciation_for_date
from decimal import Decimal

class AssetDepreciationParametersView(generics.RetrieveUpdateAPIView):
    """
    View for managing asset depreciation parameters.
    """
    permission_classes = [IsAuthenticated]
    queryset = Asset.objects.select_related(
        "asset_category",
        "location",
        "department",
        "assigned_to",
    ).all()
    
    def get(self, request, pk):
        """
        Get asset depreciation parameters (read from financial_info when available).
        """
        try:
            asset = self.get_object()
            fin = AssetFinancialInfo.objects.filter(asset_id=asset.id).first()
            
            data = {
                "assetId": str(asset.id),
                "depreciationRate": fin.depreciation_rate if fin and fin.depreciation_rate is not None else asset.asset_category.default_depreciation_rate,
                "depreciationStartDate": fin.depreciation_start_date if fin and fin.depreciation_start_date is not None else None,
                "expectedEndDate": getattr(fin, 'expected_date', None) if fin and getattr(fin, 'expected_date', None) is not None else None,
                "residualValue": fin.residual_value if fin and fin.residual_value is not None else 0,
                "depreciationStatus": fin.depreciation_status if fin and fin.depreciation_status is not None else None,
                "accumulatedDepreciationOpeningBalance": getattr(fin, 'acc_depreciation', None) if fin and getattr(fin, 'acc_depreciation', None) is not None else asset.accumulated_depreciation_opening_balance,
                "updatedAt": asset.updated_at,
                "updatedBy": asset.updated_by.username if asset.updated_by else None
            }
            
            return Response(
                {"success": True, "message": _("Depreciation parameters retrieved successfully"), "data": data},
                status=status.HTTP_200_OK
            )
        except Asset.DoesNotExist:
            return Response(
                {"success": False, "message": _("Asset not found")},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error retrieving depreciation parameters: {str(e)}")
            return Response(
                {"success": False, "message": _("Error retrieving depreciation parameters"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_description="Update asset depreciation parameters (store in financial_info)",
        request_body=AssetDepreciationParametersUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Parameters updated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Depreciation parameters updated successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "depreciationRate": "10.00",
                            "depreciationStartDate": "2025-01-01",
                            "expectedEndDate": "2035-01-01",
                            "residualValue": "1000.00",
                            "accumulatedDepreciationOpeningBalance": "0.00",
                            "updatedAt": "2025-01-07T11:15:00Z",
                            "updatedBy": "admin"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - validation errors"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def put(self, request, pk):
        """
        Update asset depreciation parameters (persist to financial_info table).
        """
        try:
            asset:Asset = self.get_object()
            fin, created = AssetFinancialInfo.objects.get_or_create(asset=asset)
            
            # Store old parameters for history (prefer financial_info values)
            old_parameters = {
                'depreciation_rate': fin.depreciation_rate if fin.depreciation_rate is not None else asset.asset_category.default_depreciation_rate,
                'depreciation_start_date': fin.depreciation_start_date if fin.depreciation_start_date is not None else None,
                'expected_end_date': getattr(fin, 'expected_end_date', None) if getattr(fin, 'expected_date', None) is not None else None,
                'residual_value': fin.residual_value if fin and fin.residual_value is not None else asset.asset_category.default_residual_value_percentage if asset.asset_category else None,
                'accumulated_depreciation_opening_balance': fin.acc_depreciation if fin and fin.acc_depreciation is not None else Decimal('0.00')
            }
            
            # Validate input data - accept camelCase or snake_case
            depreciation_rate = request.data.get('depreciation_rate')
            depreciation_start_date = request.data.get('depreciation_start_date')
            expected_end_date = request.data.get('expected_end_date')
            residual_value = request.data.get('residual_value')
            accumulated_depreciation_opening_balance = request.data.get('accumulated_depreciation_opening_balance')
            change_reason = request.data.get('change_reason', '')
            
            # Validation (use asset.purchase_value where relevant)
            if depreciation_rate is not None:
                depreciation_rate = Decimal(str(depreciation_rate))
                if depreciation_rate < 0 or depreciation_rate > 100:
                    raise ValidationError(_("Depreciation rate must be between 0 and 100"))
            
            if residual_value is not None:
                residual_value = Decimal(str(residual_value))
                if residual_value < 0:
                    raise ValidationError(_("Residual value cannot be negative"))
                if asset.purchase_value and residual_value >= asset.purchase_value:
                    raise ValidationError(_("Residual value must be less than asset cost")  )
            
            if depreciation_start_date and expected_end_date:
                if depreciation_start_date >= expected_end_date:
                    raise ValidationError(_("Expected end date must be after depreciation start date"))
            
            # Persist to financial_info (map field names if your model differs)
            if depreciation_rate is not None:
                fin.depreciation_rate = depreciation_rate
            
            if depreciation_start_date is not None:
                fin.depreciation_start_date = depreciation_start_date
            
            if expected_end_date is not None:
                fin.expected_end_date = expected_end_date
            
            if residual_value is not None:
                fin.residual_value = residual_value
            
            if accumulated_depreciation_opening_balance is not None:
                fin.acc_depreciation = Decimal(str(accumulated_depreciation_opening_balance))
            
            asset = fin.asset
            asset.updated_by = request.user
            asset.save(update_fields=["updated_by", "updated_at"])
            fin.save()

            #  Check the below code is required
            try:
                today = date.today()
                calc = recalculate_depreciation_for_date(asset, today)
                asset.current_value = Decimal(str(calc.get("netBookValue", asset.current_value or 0)))
                asset.save(update_fields=["current_value", "updated_by", "updated_at"])

                # Store calculation result
                from apps.assets.depreciations.services.calculation_service import store_calculation_result
                store_calculation_result(asset, calc, request.user)
            except Exception as exc:
                logger.error(f"Failed to update current_value after parameter save for asset {asset.id}: {exc}")
                asset.save()
            
            # Create history record using financial_info values
            DepreciationParametersHistory.objects.create(
                asset=asset,
                previous_depreciation_rate=old_parameters['depreciation_rate'],
                previous_depreciation_start_date=old_parameters['depreciation_start_date'],
                previous_expected_end_date=old_parameters['expected_end_date'],
                previous_residual_value=old_parameters['residual_value'],
                previous_accumulated_depreciation_opening_balance=old_parameters['accumulated_depreciation_opening_balance'],
                depreciation_rate=fin.depreciation_rate,
                depreciation_start_date=fin.depreciation_start_date,
                expected_end_date=fin.expected_end_date,
                residual_value=fin.residual_value,
                accumulated_depreciation_opening_balance=fin.acc_depreciation,
                change_reason=change_reason,
                created_by=request.user
            )
            
            # Return updated data (from financial_info)
            data = {
                "assetId": str(asset.id),
                "depreciationRate": fin.depreciation_rate if fin.depreciation_rate is not None else asset.asset_category.default_depreciation_rate,
                "depreciationStartDate": fin.depreciation_start_date if fin.depreciation_start_date is not None else None,
                "expectedEndDate": fin.expected_end_date if fin.expected_end_date is not None else None,
                "residualValue": fin.residual_value if fin.residual_value is not None else 0,
                "accumulatedDepreciationOpeningBalance": fin.acc_depreciation if fin.acc_depreciation is not None else asset.accumulated_depreciation_opening_balance,
                "updatedAt": asset.updated_at,
                "updatedBy": asset.updated_by.username if asset.updated_by else None
            }
            
            return Response(
                {
                    "success": True, 
                    "message": _("Depreciation parameters updated successfully"), 
                    "data": data
                },
                status=status.HTTP_200_OK
            )
        
        except Exception as e:
            logger.error(f"Error updating depreciation parameters: {str(e)}", exc_info=True)
            # Let the API handle the exception
            raise


class BulkDepreciationParametersView(generics.GenericAPIView):
    """
    View for bulk updating depreciation parameters.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Bulk update depreciation parameters for multiple assets",
        request_body=BulkDepreciationParametersUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Bulk update completed",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Bulk update completed",
                        "data": {
                            "updatedCount": 5,
                            "failedCount": 0,
                            "failedAssets": []
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - validation errors"),
            404: openapi.Response(description="No assets found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def post(self, request):
        """
        Bulk update depreciation parameters.
        """
        try:
            asset_ids = request.data.get('assetIds', [])
            parameters = request.data.get('parameters', {})
            
            if not asset_ids:
                return Response(
                    {"success": False, "message": _("Asset IDs are required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get assets
            assets = Asset.objects.filter(id__in=asset_ids)
            if not assets.exists():
                return Response(
                    {"success": False, "message": _("No assets found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            updated_count = 0
            failed_count = 0
            failed_assets = []
            
            for asset in assets:
                try:
                    # Store old parameters for history
                    old_parameters = {
                        'depreciation_rate': asset.depreciation_rate,
                        'depreciation_start_date': asset.depreciation_start_date,
                        'expected_end_date': asset.expected_end_date,
                        'residual_value': asset.residual_value,
                        'accumulated_depreciation_opening_balance': asset.accumulated_depreciation_opening_balance
                    }
                    
                    # Update parameters
                    if 'depreciationRate' in parameters:
                        asset.depreciation_rate = Decimal(str(parameters['depreciationRate']))
                    if 'depreciationStartDate' in parameters:
                        asset.depreciation_start_date = parameters['depreciationStartDate']
                    if 'expectedEndDate' in parameters:
                        asset.expected_end_date = parameters['expectedEndDate']
                    if 'residualValue' in parameters:
                        asset.residual_value = Decimal(str(parameters['residualValue']))
                    if 'accumulatedDepreciationOpeningBalance' in parameters:
                        asset.accumulated_depreciation_opening_balance = Decimal(str(parameters['accumulatedDepreciationOpeningBalance']))
                    
                    asset.updated_by = request.user
                    asset.save()
                    
                    # Create history record
                    DepreciationParametersHistory.objects.create(
                        asset=asset,
                        previous_depreciation_rate=old_parameters['depreciation_rate'],
                        previous_depreciation_start_date=old_parameters['depreciation_start_date'],
                        previous_expected_end_date=old_parameters['expected_end_date'],
                        previous_residual_value=old_parameters['residual_value'],
                        previous_accumulated_depreciation_opening_balance=old_parameters['accumulated_depreciation_opening_balance'],
                        depreciation_rate=asset.depreciation_rate,
                        depreciation_start_date=asset.depreciation_start_date,
                        expected_end_date=asset.expected_end_date,
                        residual_value=asset.residual_value,
                        accumulated_depreciation_opening_balance=asset.accumulated_depreciation_opening_balance,
                        change_reason=f"Bulk update - {request.data.get('changeReason', '')}",
                        created_by=request.user
                    )
                    
                    updated_count += 1
                    
                except Exception as e:
                    failed_count += 1
                    failed_assets.append({
                        "assetId": str(asset.id),
                        "reason": str(e)
                    })
            
            return Response(
                {
                    "success": True,
                    "message": _("Bulk update completed"),
                    "data": {
                        "updatedCount": updated_count,
                        "failedCount": failed_count,
                        "failedAssets": failed_assets
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error in bulk update: {str(e)}")
            return Response(
                {"success": False, "message": _("Error in bulk update"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BulkDepreciationParametersPreviewView(generics.GenericAPIView):
    """
    View for previewing bulk depreciation parameters update.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """
        Preview bulk update of depreciation parameters.
        """
        try:
            asset_ids = request.data.get('assetIds', [])
            parameters = request.data.get('parameters', {})
            
            if not asset_ids:
                return Response(
                    {"success": False, "message": _("Asset IDs are required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get assets
            assets = Asset.objects.filter(id__in=asset_ids)
            if not assets.exists():
                return Response(
                    {"success": False, "message": _("No assets found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            preview_data = []
            
            for asset in assets:
                current_parameters = {
                    "depreciationRate": asset.depreciation_rate,
                    "depreciationStartDate": asset.depreciation_start_date,
                    "expectedEndDate": asset.expected_end_date,
                    "residualValue": asset.residual_value,
                    "accumulatedDepreciationOpeningBalance": asset.accumulated_depreciation_opening_balance
                }
                
                new_parameters = current_parameters.copy()
                validation_issues = []
                
                # Apply new parameters
                if 'depreciationRate' in parameters:
                    new_rate = Decimal(str(parameters['depreciationRate']))
                    if new_rate < 0 or new_rate > 100:
                        validation_issues.append("Depreciation rate must be between 0 and 100")
                    else:
                        new_parameters["depreciationRate"] = new_rate
                
                if 'residualValue' in parameters:
                    new_residual = Decimal(str(parameters['residualValue']))
                    if new_residual < 0:
                        validation_issues.append("Residual value cannot be negative")
                    elif asset.purchase_value and new_residual >= asset.purchase_value:
                        validation_issues.append("Residual value must be less than asset cost")
                    else:
                        new_parameters["residualValue"] = new_residual
                
                if 'depreciationStartDate' in parameters:
                    new_parameters["depreciationStartDate"] = parameters['depreciationStartDate']
                
                if 'expectedEndDate' in parameters:
                    new_parameters["expectedEndDate"] = parameters['expectedEndDate']
                
                if 'accumulatedDepreciationOpeningBalance' in parameters:
                    new_parameters["accumulatedDepreciationOpeningBalance"] = Decimal(str(parameters['accumulatedDepreciationOpeningBalance']))
                
                # Validate date relationship
                if new_parameters["depreciationStartDate"] and new_parameters["expectedEndDate"]:
                    if new_parameters["depreciationStartDate"] >= new_parameters["expectedEndDate"]:
                        validation_issues.append("Expected end date must be after depreciation start date")
                
                preview_data.append({
                    "assetId": str(asset.id),
                    "assetName": asset.asset_name,
                    "currentParameters": current_parameters,
                    "newParameters": new_parameters,
                    "validationIssues": validation_issues
                })
            
            return Response(
                {
                    "success": True,
                    "message": _("Preview generated successfully"),
                    "data": {
                        "assets": preview_data
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error generating preview: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating preview"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DepreciationParametersHistoryView(generics.ListAPIView):
    """
    View for depreciation parameters history.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    @swagger_auto_schema(
        operation_description="Get depreciation parameters history for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description="Asset ID to get history for",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True
            ),
            openapi.Parameter(
                'page',
                openapi.IN_QUERY,
                description="Page number for pagination",
                type=openapi.TYPE_INTEGER,
                default=1
            ),
            openapi.Parameter(
                'pageSize',
                openapi.IN_QUERY,
                description="Number of records per page",
                type=openapi.TYPE_INTEGER,
                default=10
            )
        ],
        responses={
            200: openapi.Response(
                description="History retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "History retrieved successfully",
                        "data": {
                            "totalRecords": 25,
                            "totalPages": 3,
                            "currentPage": 1,
                            "records": [
                                {
                                    "id": "123e4567-e89b-12d3-a456-426614174000",
                                    "assetId": "123e4567-e89b-12d3-a456-426614174001",
                                    "previousValues": {
                                        "depreciationRate": "8.00",
                                        "depreciationStartDate": "2024-01-01",
                                        "expectedEndDate": "2034-01-01",
                                        "residualValue": "500.00",
                                        "accumulatedDepreciationOpeningBalance": "0.00"
                                    },
                                    "newValues": {
                                        "depreciationRate": "10.00",
                                        "depreciationStartDate": "2025-01-01",
                                        "expectedEndDate": "2035-01-01",
                                        "residualValue": "1000.00",
                                        "accumulatedDepreciationOpeningBalance": "0.00"
                                    },
                                    "changeReason": "Rate adjustment",
                                    "createdAt": "2025-01-07T11:15:00Z",
                                    "createdBy": {
                                        "id": "user123",
                                        "name": "admin"
                                    }
                                }
                            ]
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - asset_id is required"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Get depreciation parameters history for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get history records
            history_records = DepreciationParametersHistory.objects.filter(asset=asset).order_by('-created_at')
            
            # Pagination
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('pageSize', 10))
            start_index = (page - 1) * page_size
            end_index = start_index + page_size
            
            total_records = history_records.count()
            total_pages = (total_records + page_size - 1) // page_size
            
            paginated_records = history_records[start_index:end_index]
            
            records_data = []
            for record in paginated_records:
                records_data.append({
                    "id": str(record.id),
                    "assetId": str(record.asset.id),
                    "previousValues": {
                        "depreciationRate": record.previous_depreciation_rate,
                        "depreciationStartDate": record.previous_depreciation_start_date,
                        "expectedEndDate": record.previous_expected_end_date,
                        "residualValue": record.previous_residual_value,
                        "accumulatedDepreciationOpeningBalance": record.previous_accumulated_depreciation_opening_balance
                    },
                    "newValues": {
                        "depreciationRate": record.depreciation_rate,
                        "depreciationStartDate": record.depreciation_start_date,
                        "expectedEndDate": record.expected_end_date,
                        "residualValue": record.residual_value,
                        "accumulatedDepreciationOpeningBalance": record.accumulated_depreciation_opening_balance
                    },
                    "changeReason": record.change_reason,
                    "createdAt": record.created_at,
                    "createdBy": {
                        "id": str(record.created_by.id) if record.created_by else None,
                        "name": record.created_by.username if record.created_by else None
                    }
                })
            
            return Response(
                {
                    "success": True,
                    "message": _("History retrieved successfully"),
                    "data": {
                        "totalRecords": total_records,
                        "totalPages": total_pages,
                        "currentPage": page,
                        "records": records_data
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error retrieving history: {str(e)}")
            return Response(
                {"success": False, "message": _("Error retrieving history"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DepreciationParametersHistoryExportView(generics.GenericAPIView):
    """
    View for exporting depreciation parameters history.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Export depreciation parameters history for an asset as CSV",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description="Asset ID to export history for",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="CSV file with depreciation parameters history",
                schema=openapi.Schema(
                    type=openapi.TYPE_FILE,
                    format=openapi.FORMAT_BINARY
                ),
                headers={
                    'Content-Disposition': openapi.Schema(
                        type=openapi.TYPE_STRING,
                        description='attachment; filename="depreciation_history_[asset_name]_[date].csv"'
                    ),
                    'Content-Type': openapi.Schema(
                        type=openapi.TYPE_STRING,
                        description='text/csv'
                    )
                }
            ),
            400: openapi.Response(description="Bad request - asset_id is required"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Export depreciation parameters history for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get history records
            history_records = DepreciationParametersHistory.objects.filter(asset=asset).order_by('-created_at')
            
            # Create CSV response
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="depreciation_history_{asset.asset_name}_{date.today().isoformat()}.csv"'
            
            writer = csv.writer(response)
            writer.writerow([
                'Date', 'User', 'Previous Depreciation Rate', 'New Depreciation Rate',
                'Previous Start Date', 'New Start Date', 'Previous End Date', 'New End Date',
                'Previous Residual Value', 'New Residual Value',
                'Previous Opening Balance', 'New Opening Balance', 'Reason'
            ])
            
            for record in history_records:
                writer.writerow([
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.created_by.username if record.created_by else '',
                    record.previous_depreciation_rate or '',
                    record.depreciation_rate or '',
                    record.previous_depreciation_start_date or '',
                    record.depreciation_start_date or '',
                    record.previous_expected_end_date or '',
                    record.expected_end_date or '',
                    record.previous_residual_value or '',
                    record.residual_value or '',
                    record.previous_accumulated_depreciation_opening_balance or '',
                    record.accumulated_depreciation_opening_balance or '',
                    record.change_reason or ''
                ])
            
            return response
            
        except Exception as e:
            logger.error(f"Error exporting history: {str(e)}")
            return Response(
                {"success": False, "message": _("Error exporting history"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

