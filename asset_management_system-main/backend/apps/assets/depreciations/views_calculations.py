"""
Views for depreciation calculations and NBV.
"""

import logging
from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from django.http import HttpResponse
from datetime import date
from decimal import Decimal
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from apps.assets.models import Asset
from apps.assets.depreciations.models import NBVHistory
from apps.assets.depreciations.services.calculation_service import (
    calculate_depreciable_amount,
    calculate_annual_depreciation,
    calculate_daily_depreciation_rate,
    calculate_depreciation_for_date,
    recalculate_depreciation_after_parameter_changes,
    generate_nbv_projection,
    compare_actual_vs_projected_nbv,
    store_nbv_history,
    recalculate_depreciation_for_date,
    get_all_assets_nbv_pandas,
    calculate_single_asset_nbv_optimized
)

from apps.assets.financial_info.models import AssetFinancialInfo
from apps.assets.depreciations.models import DepreciationParametersHistory

logger = logging.getLogger(__name__)


class DepreciationCalculationViewSet(viewsets.ViewSet):
    """
    ViewSet for depreciation calculations.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate depreciable amount for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to calculate depreciable amount for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            ),
            openapi.Parameter(
                'calculation_date',
                openapi.IN_QUERY,
                description='Date to calculate depreciable amount as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="Depreciable amount calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Depreciable amount calculated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "calculationDate": "2024-01-15",
                            "assetCost": "50000.00",
                            "residualValue": "5000.00",
                            "depreciableAmount": "45000.00"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            500: openapi.Response(description="Internal server error")
        }
    )
    @action(detail=False, methods=['get'], url_path='calculate-depreciable-amount')
    def calculate_depreciable_amount(self, request):
        """
        Calculate depreciable amount for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            calculation_date = request.query_params.get('calculation_date')
            if calculation_date:
                calculation_date = date.fromisoformat(calculation_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = calculate_depreciable_amount(asset, calculation_date)
            
            return Response(
                {"success": True, "message": _("Depreciable amount calculated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating depreciable amount: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating depreciable amount"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_description="Calculate annual depreciation for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to calculate annual depreciation for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            ),
            openapi.Parameter(
                'calculation_date',
                openapi.IN_QUERY,
                description='Date to calculate annual depreciation as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="Annual depreciation calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Annual depreciation calculated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "calculationDate": "2024-01-15",
                            "depreciableAmount": "45000.00",
                            "depreciationRate": "20.00",
                            "annualDepreciation": "9000.00",
                            "depreciationMethod": "straight_line"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            500: openapi.Response(description="Internal server error")
        }
    )
    @action(detail=False, methods=['get'], url_path='annual-depreciation')
    def annual_depreciation(self, request):
        """
        Calculate annual depreciation for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            calculation_date = request.query_params.get('calculation_date')
            if calculation_date:
                calculation_date = date.fromisoformat(calculation_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = calculate_annual_depreciation(asset, calculation_date)
            
            return Response(
                {"success": True, "message": _("Annual depreciation calculated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating annual depreciation: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating annual depreciation"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssetDepreciationView(generics.GenericAPIView):
    """
    View for asset-specific depreciation calculations.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate depreciation for a specific asset and date",
        manual_parameters=[
            openapi.Parameter(
                'report_date',
                openapi.IN_QUERY,
                description='Date to calculate depreciation as of',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=True,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="Depreciation calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Depreciation calculated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "reportDate": "2024-01-15",
                            "depreciationForDate": "750.00",
                            "cumulativeDepreciation": "15000.00",
                            "netBookValue": "35000.00",
                            "depreciationMethod": "straight_line"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Report date is required"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request, asset_id):
        """
        Calculate depreciation for a specific date.
        """
        try:
            report_date = request.query_params.get('report_date')
            if not report_date:
                return Response(
                    {"success": False, "message": _("Report date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            report_date = date.fromisoformat(report_date)
            result = calculate_depreciation_for_date(asset, report_date)
            
            return Response(
                {"success": True, "message": _("Depreciation calculated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating depreciation for date: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating depreciation"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssetDailyDepreciationRateView(generics.GenericAPIView):
    """
    View for calculating daily depreciation rate.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate daily depreciation rate for a specific asset",
        manual_parameters=[
            openapi.Parameter(
                'calculation_date',
                openapi.IN_QUERY,
                description='Date to calculate daily depreciation rate as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="Daily depreciation rate calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Daily depreciation rate calculated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "calculationDate": "2024-01-15",
                            "annualDepreciationRate": "20.00",
                            "dailyDepreciationRate": "0.0548",
                            "dailyDepreciationAmount": "24.66",
                            "depreciationMethod": "straight_line"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Invalid date format"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request, asset_id):
        """
        Calculate daily depreciation rate for an asset.
        """
        try:
            calculation_date = request.query_params.get('calculation_date')
            if calculation_date:
                calculation_date = date.fromisoformat(calculation_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = calculate_daily_depreciation_rate(asset, calculation_date)
            
            return Response(
                {"success": True, "message": _("Daily depreciation rate calculated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating daily depreciation rate: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating daily depreciation rate"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssetNBVView(generics.GenericAPIView):
    """
    View for calculating Net Book Value.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate Net Book Value for a specific asset",
        manual_parameters=[
            openapi.Parameter(
                'as_of_date',
                openapi.IN_QUERY,
                description='Date to calculate NBV as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="Net Book Value calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Net Book Value calculated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "asOfDate": "2024-01-15",
                            "assetCost": "50000.00",
                            "totalDepreciation": "15000.00",
                            "netBookValue": "35000.00",
                            "residualValue": "5000.00",
                            "residualValueReached": False,
                            "depreciationMethod": "straight_line"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Invalid date format"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request, asset_id):
        """
        Calculate Net Book Value for an asset using optimized single-query approach.
        """
        try:
            as_of_date = request.query_params.get('as_of_date')

            if as_of_date:
                as_of_date = date.fromisoformat(as_of_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = calculate_single_asset_nbv_optimized(asset, as_of_date)
            
            # Store NBV history
            store_nbv_history(asset, result, request.user)
            
            return Response(
                {"success": True, "message": _("Net Book Value calculated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating NBV: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating NBV"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NBVHistoryView(generics.ListAPIView):
    """
    View for NBV history.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get NBV history for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to get NBV history for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            )
        ],
        responses={
            200: openapi.Response(
                description="NBV history retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "NBV history retrieved successfully",
                        "data": {
                            "records": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440001",
                                    "assetId": "550e8400-e29b-41d4-a716-446655440000",
                                    "calculationDate": "2024-01-15T10:30:00Z",
                                    "asOfDate": "2024-01-15",
                                    "assetCost": "50000.00",
                                    "totalDepreciation": "15000.00",
                                    "residualValue": "5000.00",
                                    "netBookValue": "35000.00",
                                    "residualValueReached": False,
                                    "createdAt": "2024-01-15T10:30:00Z",
                                    "createdBy": {
                                        "id": "user123",
                                        "name": "john.doe"
                                    }
                                }
                            ]
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Get NBV history for an asset.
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
            history_records = NBVHistory.objects.filter(asset=asset).order_by('-calculation_date')
            
            records_data = []
            for record in history_records:
                records_data.append({
                    "id": str(record.id),
                    "assetId": str(record.asset.id),
                    "calculationDate": record.calculation_date,
                    "asOfDate": record.as_of_date,
                    "assetCost": record.asset_cost,
                    "totalDepreciation": record.total_depreciation,
                    "residualValue": record.residual_value,
                    "netBookValue": record.net_book_value,
                    "residualValueReached": record.residual_value_reached,
                    "createdAt": record.created_at,
                    "createdBy": {
                        "id": str(record.created_by.id) if record.created_by else None,
                        "name": record.created_by.username if record.created_by else None
                    }
                })
            
            return Response(
                {
                    "success": True,
                    "message": _("NBV history retrieved successfully"),
                    "data": {
                        "records": records_data
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error retrieving NBV history: {str(e)}")
            return Response(
                {"success": False, "message": _("Error retrieving NBV history"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NBVHistoryExportView(generics.GenericAPIView):
    """
    View for exporting NBV history.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Export NBV history for an asset as CSV",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to export NBV history for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            )
        ],
        responses={
            200: openapi.Response(
                description="NBV history exported successfully as CSV file",
                content={
                    'text/csv': openapi.Schema(
                        type=openapi.TYPE_STRING,
                        description='CSV file containing NBV history data'
                    )
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Export NBV history for an asset.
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
            history_records = NBVHistory.objects.filter(asset=asset).order_by('-calculation_date')
            
            # Create CSV response
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="nbv_history_{asset.asset_name}_{date.today().isoformat()}.csv"'
            
            import csv
            writer = csv.writer(response)
            writer.writerow([
                'Calculation Date', 'As Of Date', 'Asset Cost', 'Total Depreciation',
                'Residual Value', 'Net Book Value', 'Residual Value Reached', 'Created By'
            ])
            
            for record in history_records:
                writer.writerow([
                    record.calculation_date.strftime('%Y-%m-%d %H:%M:%S'),
                    record.as_of_date.strftime('%Y-%m-%d'),
                    record.asset_cost,
                    record.total_depreciation,
                    record.residual_value,
                    record.net_book_value,
                    record.residual_value_reached,
                    record.created_by.username if record.created_by else ''
                ])
            
            return response
            
        except Exception as e:
            logger.error(f"Error exporting NBV history: {str(e)}")
            return Response(
                {"success": False, "message": _("Error exporting NBV history"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NBVProjectionView(generics.GenericAPIView):
    """
    View for NBV projection.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Generate NBV projection for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to generate NBV projection for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            ),
            openapi.Parameter(
                'interval',
                openapi.IN_QUERY,
                description='Projection interval (monthly, quarterly, yearly)',
                type=openapi.TYPE_STRING,
                required=False,
                default='monthly',
                example='monthly'
            ),
            openapi.Parameter(
                'start_date',
                openapi.IN_QUERY,
                description='Start date for projection (optional)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-01'
            ),
            openapi.Parameter(
                'end_date',
                openapi.IN_QUERY,
                description='End date for projection (optional)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-12-31'
            )
        ],
        responses={
            200: openapi.Response(
                description="NBV projection generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "NBV projection generated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "interval": "monthly",
                            "startDate": "2024-01-01",
                            "endDate": "2024-12-31",
                            "projections": [
                                {
                                    "date": "2024-01-31",
                                    "netBookValue": "48000.00",
                                    "totalDepreciation": "2000.00",
                                    "monthlyDepreciation": "2000.00"
                                },
                                {
                                    "date": "2024-02-29",
                                    "netBookValue": "46000.00",
                                    "totalDepreciation": "4000.00",
                                    "monthlyDepreciation": "2000.00"
                                }
                            ]
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Generate NBV projection for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            interval = request.query_params.get('interval', 'monthly')
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            
            if start_date:
                start_date = date.fromisoformat(start_date)
            if end_date:
                end_date = date.fromisoformat(end_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = generate_nbv_projection(asset, interval, start_date, end_date)
            
            return Response(
                {"success": True, "message": _("NBV projection generated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error generating NBV projection: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating NBV projection"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NBVComparisonView(generics.GenericAPIView):
    """
    View for comparing actual vs projected NBV.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Compare actual vs projected NBV for an asset",
        manual_parameters=[
            openapi.Parameter(
                'asset_id',
                openapi.IN_QUERY,
                description='Asset ID to compare NBV for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
                example='550e8400-e29b-41d4-a716-446655440000'
            ),
            openapi.Parameter(
                'projection_date',
                openapi.IN_QUERY,
                description='Date for which projection was made (optional)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-01'
            ),
            openapi.Parameter(
                'as_of_date',
                openapi.IN_QUERY,
                description='Date to compare actual NBV as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="NBV comparison generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "NBV comparison generated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "comparisonDate": "2024-01-15",
                            "projectionDate": "2024-01-01",
                            "actualNBV": "48500.00",
                            "projectedNBV": "48000.00",
                            "variance": "500.00",
                            "variancePercentage": "1.04",
                            "analysis": {
                                "status": "favorable",
                                "reason": "Actual NBV is higher than projected due to lower than expected depreciation"
                            }
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Asset ID is required"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Compare actual vs projected NBV for an asset.
        """
        try:
            asset_id = request.query_params.get('asset_id')
            if not asset_id:
                return Response(
                    {"success": False, "message": _("Asset ID is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            projection_date = request.query_params.get('projection_date')
            as_of_date = request.query_params.get('as_of_date')
            
            if projection_date:
                projection_date = date.fromisoformat(projection_date)
            if as_of_date:
                as_of_date = date.fromisoformat(as_of_date)

            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            result = compare_actual_vs_projected_nbv(asset, projection_date, as_of_date)
            
            return Response(
                {"success": True, "message": _("NBV comparison generated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error generating NBV comparison: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating NBV comparison"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class DepreciationRecalculationView(generics.GenericAPIView):
    """
    View for depreciation recalculation after parameter changes.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Preview depreciation recalculation after parameter changes",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'depreciationRate': openapi.Schema(
                    type=openapi.TYPE_NUMBER,
                    description='New depreciation rate (optional)',
                    example=20.0
                ),
                'depreciationStartDate': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format=openapi.FORMAT_DATE,
                    description='New depreciation start date (optional)',
                    example='2024-01-01'
                ),
                'expectedEndDate': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format=openapi.FORMAT_DATE,
                    description='New expected end date (optional)',
                    example='2029-01-01'
                ),
                'residualValue': openapi.Schema(
                    type=openapi.TYPE_NUMBER,
                    description='New residual value (optional)',
                    example=5000.0
                ),
                'accumulatedDepreciationOpeningBalance': openapi.Schema(
                    type=openapi.TYPE_NUMBER,
                    description='New accumulated depreciation opening balance (optional)',
                    example=0.0
                ),
                'reportDate': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format=openapi.FORMAT_DATE,
                    description='Date to calculate recalculation as of (optional, defaults to today)',
                    example='2024-01-15'
                )
            }
        ),
        responses={
            200: openapi.Response(
                description="Recalculation preview generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Recalculation preview generated successfully",
                        "data": {
                            "assetId": "550e8400-e29b-41d4-a716-446655440000",
                            "assetName": "Office Computer",
                            "reportDate": "2024-01-15",
                            "oldCalculations": {
                                "netBookValue": "35000.00",
                                "totalDepreciation": "15000.00"
                            },
                            "newCalculations": {
                                "netBookValue": "32000.00",
                                "totalDepreciation": "18000.00"
                            },
                            "impact": {
                                "nbvDifference": "-3000.00",
                                "depreciationDifference": "3000.00"
                            }
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Invalid parameters"),
            404: openapi.Response(description="Asset not found"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def post(self, request, asset_id):
        """
        Preview depreciation recalculation after parameter changes.
        """
        try:
            # Get current asset parameters
            try:
                asset = Asset.objects.select_related('financial_info').get(id=asset_id)
                fin: AssetFinancialInfo = asset.financial_info if hasattr(asset, 'financial_info') else None

            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
                        
            old_parameters = {
                'depreciation_rate': fin.depreciation_rate,
                'depreciation_start_date': fin.depreciation_start_date,
                'expected_end_date': getattr(fin, 'expected_date', None) if fin and getattr(fin, 'expected_date', None) is not None else None,
                'residual_value': fin.residual_value,
                'accumulated_depreciation_opening_balance': getattr(fin, 'acc_depreciation', None) if fin and getattr(fin, 'acc_depreciation', None) is not None else asset.accumulated_depreciation_opening_balance,
            }
            
            # Get new parameters from request
            new_parameters = {}
            if 'depreciation_rate' in request.data:
                new_parameters['depreciation_rate'] = Decimal(str(request.data['depreciation_rate']))
            if 'depreciation_start_date' in request.data:
                new_parameters['depreciation_start_date'] = request.data['depreciation_start_date']
            if 'expected_end_date' in request.data:
                new_parameters['expected_end_date'] = request.data['expected_end_date']
            if 'residual_value' in request.data:
                new_parameters['residual_value'] = Decimal(str(request.data['residual_value']))
            if 'accumulated_depreciation_opening_balance' in request.data:
                new_parameters['accumulated_depreciation_opening_balance'] = Decimal(str(request.data['accumulated_depreciation_opening_balance']))
            
            report_date = request.data.get('reportDate')
            if report_date:
                report_date = date.fromisoformat(report_date)
            
            result = recalculate_depreciation_after_parameter_changes(
                asset, old_parameters, new_parameters, report_date
            )
            
            return Response(
                {"success": True, "message": _("Recalculation preview generated successfully"), "data": result},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error generating recalculation preview: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating recalculation preview"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AllAssetsNBVPandasView(generics.GenericAPIView):
    """
    Optimized view for getting all active assets with their NBV using pandas vectorization.
    
    Uses single database query with vectorized pandas operations instead of N+1 queries.
    Performance: ~95% faster than loop-based approaches for bulk operations.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get all active assets with their NBV values using pandas optimization",
        manual_parameters=[
            openapi.Parameter(
                'as_of_date',
                openapi.IN_QUERY,
                description='Date to calculate NBV as of (optional, defaults to today)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                example='2024-01-15'
            )
        ],
        responses={
            200: openapi.Response(
                description="All assets NBV retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "All assets NBV retrieved successfully",
                        "data": [
                            {
                                "assetId": "550e8400-e29b-41d4-a716-446655440000",
                                "nbv": 35000.00
                            },
                            {
                                "assetId": "660e8400-e29b-41d4-a716-446655440001",
                                "nbv": 28500.50
                            }
                        ]
                    }
                }
            ),
            400: openapi.Response(description="Bad request - Invalid date format"),
            500: openapi.Response(description="Internal server error")
        }
    )
    def get(self, request):
        """
        Get all active assets with their NBV values.
        
        Single query + vectorized pandas calculations for optimal performance.
        """
        try:
            as_of_date = request.query_params.get('as_of_date')
            
            if as_of_date:
                as_of_date = date.fromisoformat(as_of_date)
            
            result = get_all_assets_nbv_pandas(as_of_date=as_of_date)
            
            return Response(
                {
                    "success": True,
                    "message": _("All assets NBV retrieved successfully"),
                    "data": result
                },
                status=status.HTTP_200_OK
            )
        
        except ValueError as e:
            logger.warning(f"Error in all assets NBV pandas: {str(e)}")
            return Response(
                {
                    "success": False,
                    "message": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error retrieving all assets NBV with pandas: {str(e)}")
            return Response(
                {
                    "success": False,
                    "message": _("Error retrieving all assets NBV"),
                    "error": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
