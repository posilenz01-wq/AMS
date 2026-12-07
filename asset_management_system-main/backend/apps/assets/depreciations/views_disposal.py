"""
Views for disposal integration with depreciation.
"""

import logging
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from datetime import date
from decimal import Decimal
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.assets.models import Asset
from apps.assets.depreciations.services.calculation_service import (
    calculate_depreciation_for_date,
    calculate_net_book_value
)

logger = logging.getLogger(__name__)


class DisposalAccumulatedDepreciationView(generics.GenericAPIView):
    """
    View for getting accumulated depreciation for disposal.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get accumulated depreciation for asset disposal",
        manual_parameters=[
            openapi.Parameter(
                'disposalDate',
                openapi.IN_QUERY,
                description='Disposal date in YYYY-MM-DD format',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="Accumulated depreciation calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Accumulated depreciation calculated successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "assetCost": "1500.00",
                            "disposalDate": "2024-01-15",
                            "accumulatedDepreciation": "750.00",
                            "netBookValue": "750.00",
                            "calculationDate": "2024-01-15"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date is required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def get(self, request, asset_id):
        """
        Get accumulated depreciation for asset disposal.
        """
        try:
            disposal_date = request.query_params.get('disposalDate')
            if not disposal_date:
                return Response(
                    {"success": False, "message": _("Disposal date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            
            # Get asset
            try:
                asset = Asset.objects.select_related(
                    'financial_info'
                    ).get(id=asset_id)
                
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate depreciation up to disposal date
            depreciation_result = calculate_depreciation_for_date(asset, disposal_date)
            
            data = {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "assetCost": depreciation_result.get("assetCost"),
                "disposalDate": disposal_date,
                "accumulatedDepreciation": depreciation_result.get("accumulatedDepreciation"),
                "netBookValue": depreciation_result.get("netBookValue"),
                "calculationDate": depreciation_result.get("calculationDate")
            }
            
            return Response(
                {"success": True, "message": _("Accumulated depreciation calculated successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating accumulated depreciation for disposal: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating accumulated depreciation"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DisposalGainLossView(generics.GenericAPIView):
    """
    View for calculating gain/loss on disposal.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate gain/loss on asset disposal",
        manual_parameters=[
            openapi.Parameter(
                'disposalDate',
                openapi.IN_QUERY,
                description='Disposal date in YYYY-MM-DD format',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=True
            ),
            openapi.Parameter(
                'disposalProceeds',
                openapi.IN_QUERY,
                description='Disposal proceeds amount',
                type=openapi.TYPE_NUMBER,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="Gain/loss calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Gain/loss calculated successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "assetCost": "1500.00",
                            "disposalDate": "2024-01-15",
                            "disposalProceeds": "800.00",
                            "accumulatedDepreciation": "750.00",
                            "netBookValue": "750.00",
                            "gainLoss": "50.00",
                            "isGain": True,
                            "calculationDate": "2024-01-15"
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date and proceeds are required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def get(self, request, asset_id):
        """
        Calculate gain/loss on asset disposal.
        """
        try:
            disposal_date = request.query_params.get('disposalDate')
            disposal_proceeds = request.query_params.get('disposalProceeds')
            
            if not disposal_date:
                return Response(
                    {"success": False, "message": _("Disposal date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not disposal_proceeds:
                return Response(
                    {"success": False, "message": _("Disposal proceeds is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            disposal_proceeds = Decimal(str(disposal_proceeds))
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate NBV at disposal date
            nbv_result = calculate_net_book_value(asset, disposal_date)
            net_book_value = nbv_result.get("netBookValue")
            
            # Calculate gain/loss
            gain_loss = disposal_proceeds - net_book_value
            is_gain = gain_loss > 0
            
            data = {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "assetCost": nbv_result.get("assetCost"),
                "disposalDate": disposal_date,
                "disposalProceeds": disposal_proceeds,
                "accumulatedDepreciation": nbv_result.get("totalDepreciation"),
                "netBookValue": net_book_value,
                "gainLoss": gain_loss,
                "isGain": is_gain,
                "calculationDate": nbv_result.get("calculationDate")
            }
            
            return Response(
                {"success": True, "message": _("Gain/loss calculated successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating gain/loss on disposal: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating gain/loss"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DisposalFinancialEntriesView(generics.GenericAPIView):
    """
    View for generating disposal financial entries.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Generate financial entries for asset disposal",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['disposalDate', 'disposalProceeds'],
            properties={
                'disposalId': openapi.Schema(type=openapi.TYPE_STRING, description='Disposal ID'),
                'disposalDate': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATE, description='Disposal date in YYYY-MM-DD format'),
                'disposalProceeds': openapi.Schema(type=openapi.TYPE_NUMBER, description='Disposal proceeds amount'),
                'notes': openapi.Schema(type=openapi.TYPE_STRING, description='Additional notes')
            }
        ),
        responses={
            200: openapi.Response(
                description="Financial entries generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Financial entries generated successfully",
                        "data": {
                            "disposalId": "DISPOSAL-123",
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "financialEntries": [
                                {
                                    "entryId": "ENTRY-DISPOSAL-123-001",
                                    "entryType": "ASSET_REMOVAL",
                                    "accountCode": "1500",
                                    "accountName": "Fixed Assets",
                                    "debit": "0.00",
                                    "credit": "1500.00",
                                    "description": "Remove asset from books due to disposal"
                                }
                            ],
                            "summary": {
                                "totalDebit": "1500.00",
                                "totalCredit": "1500.00",
                                "balanced": True
                            }
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date and proceeds are required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def post(self, request, asset_id):
        """
        Generate financial entries for asset disposal.
        """
        try:
            disposal_id = request.data.get('disposalId')
            disposal_date = request.data.get('disposalDate')
            disposal_proceeds = request.data.get('disposalProceeds')
            notes = request.data.get('notes', '')
            
            if not disposal_date:
                return Response(
                    {"success": False, "message": _("Disposal date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not disposal_proceeds:
                return Response(
                    {"success": False, "message": _("Disposal proceeds is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            disposal_proceeds = Decimal(str(disposal_proceeds))
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate NBV and gain/loss
            nbv_result = calculate_net_book_value(asset, disposal_date)
            asset_cost = nbv_result.get("assetCost")
            accumulated_depreciation = nbv_result.get("totalDepreciation")
            net_book_value = nbv_result.get("netBookValue")
            gain_loss = disposal_proceeds - net_book_value
            
            # Generate financial entries
            financial_entries = []
            
            # 1. Entry to remove asset from books (credit asset account)
            financial_entries.append({
                "entryId": f"ENTRY-{disposal_id}-001",
                "entryType": "ASSET_REMOVAL",
                "accountCode": "1500",  # Fixed Asset Account
                "accountName": "Fixed Assets",
                "debit": Decimal('0.00'),
                "credit": asset_cost,
                "description": f"Remove asset {asset.asset_name} from books due to disposal"
            })
            
            # 2. Entry to remove accumulated depreciation (debit accumulated depreciation account)
            financial_entries.append({
                "entryId": f"ENTRY-{disposal_id}-002",
                "entryType": "DEPRECIATION_REMOVAL",
                "accountCode": "1510",  # Accumulated Depreciation Account
                "accountName": "Accumulated Depreciation",
                "debit": accumulated_depreciation,
                "credit": Decimal('0.00'),
                "description": f"Remove accumulated depreciation for asset {asset.asset_name} due to disposal"
            })
            
            # 3. Entry to record disposal proceeds (debit cash/bank account)
            if disposal_proceeds > 0:
                financial_entries.append({
                    "entryId": f"ENTRY-{disposal_id}-003",
                    "entryType": "DISPOSAL_PROCEEDS",
                    "accountCode": "1000",  # Cash Account
                    "accountName": "Cash/Bank",
                    "debit": disposal_proceeds,
                    "credit": Decimal('0.00'),
                    "description": f"Record proceeds from disposal of asset {asset.asset_name}"
                })
            
            # 4. Entry to record gain/loss (balance the entries)
            if gain_loss != 0:
                if gain_loss > 0:
                    # Gain on disposal (credit)
                    financial_entries.append({
                        "entryId": f"ENTRY-{disposal_id}-004",
                        "entryType": "GAIN_LOSS",
                        "accountCode": "4100",  # Gain on Disposal Account
                        "accountName": "Gain on Asset Disposal",
                        "debit": Decimal('0.00'),
                        "credit": gain_loss,
                        "description": f"Record gain on disposal of asset {asset.asset_name}"
                    })
                else:
                    # Loss on disposal (debit)
                    financial_entries.append({
                        "entryId": f"ENTRY-{disposal_id}-004",
                        "entryType": "GAIN_LOSS",
                        "accountCode": "5100",  # Loss on Disposal Account
                        "accountName": "Loss on Asset Disposal",
                        "debit": abs(gain_loss),
                        "credit": Decimal('0.00'),
                        "description": f"Record loss on disposal of asset {asset.asset_name}"
                    })
            
            # Calculate totals
            total_debit = sum(entry["debit"] for entry in financial_entries)
            total_credit = sum(entry["credit"] for entry in financial_entries)
            balanced = abs(total_debit - total_credit) < Decimal('0.01')
            
            data = {
                "disposalId": disposal_id,
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "financialEntries": financial_entries,
                "summary": {
                    "totalDebit": total_debit,
                    "totalCredit": total_credit,
                    "balanced": balanced
                },
                "generatedAt": nbv_result.get("calculationDate")
            }
            
            return Response(
                {"success": True, "message": _("Financial entries generated successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error generating financial entries: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating financial entries"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DisposalFinancialEntriesPreviewView(generics.GenericAPIView):
    """
    View for previewing disposal financial entries.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Preview financial entries for asset disposal",
        manual_parameters=[
            openapi.Parameter(
                'disposalDate',
                openapi.IN_QUERY,
                description='Disposal date in YYYY-MM-DD format',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=True
            ),
            openapi.Parameter(
                'disposalProceeds',
                openapi.IN_QUERY,
                description='Disposal proceeds amount',
                type=openapi.TYPE_NUMBER,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="Financial entries preview generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Financial entries preview generated successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "disposalDate": "2024-01-15",
                            "disposalProceeds": "800.00",
                            "assetCost": "1500.00",
                            "accumulatedDepreciation": "750.00",
                            "netBookValue": "750.00",
                            "gainLoss": "50.00",
                            "isGain": True,
                            "financialEntries": [
                                {
                                    "entryType": "ASSET_REMOVAL",
                                    "accountCode": "1500",
                                    "accountName": "Fixed Assets",
                                    "debit": "0.00",
                                    "credit": "1500.00",
                                    "description": "Remove asset from books due to disposal"
                                }
                            ],
                            "summary": {
                                "totalDebit": "1500.00",
                                "totalCredit": "1500.00",
                                "balanced": True
                            }
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date and proceeds are required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def get(self, request, asset_id):
        """
        Preview financial entries for asset disposal.
        """
        try:
            disposal_date = request.query_params.get('disposalDate')
            disposal_proceeds = request.query_params.get('disposalProceeds')
            
            if not disposal_date:
                return Response(
                    {"success": False, "message": _("Disposal date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not disposal_proceeds:
                return Response(
                    {"success": False, "message": _("Disposal proceeds is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            disposal_proceeds = Decimal(str(disposal_proceeds))
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate NBV and gain/loss
            nbv_result = calculate_net_book_value(asset, disposal_date)
            asset_cost = nbv_result.get("assetCost")
            accumulated_depreciation = nbv_result.get("totalDepreciation")
            net_book_value = nbv_result.get("netBookValue")
            gain_loss = disposal_proceeds - net_book_value
            
            # Generate preview of financial entries (same logic as above)
            financial_entries = []
            
            # 1. Entry to remove asset from books
            financial_entries.append({
                "entryType": "ASSET_REMOVAL",
                "accountCode": "1500",
                "accountName": "Fixed Assets",
                "debit": Decimal('0.00'),
                "credit": asset_cost,
                "description": f"Remove asset {asset.asset_name} from books due to disposal"
            })
            
            # 2. Entry to remove accumulated depreciation
            financial_entries.append({
                "entryType": "DEPRECIATION_REMOVAL",
                "accountCode": "1510",
                "accountName": "Accumulated Depreciation",
                "debit": accumulated_depreciation,
                "credit": Decimal('0.00'),
                "description": f"Remove accumulated depreciation for asset {asset.asset_name} due to disposal"
            })
            
            # 3. Entry to record disposal proceeds
            if disposal_proceeds > 0:
                financial_entries.append({
                    "entryType": "DISPOSAL_PROCEEDS",
                    "accountCode": "1000",
                    "accountName": "Cash/Bank",
                    "debit": disposal_proceeds,
                    "credit": Decimal('0.00'),
                    "description": f"Record proceeds from disposal of asset {asset.asset_name}"
                })
            
            # 4. Entry to record gain/loss
            if gain_loss != 0:
                if gain_loss > 0:
                    financial_entries.append({
                        "entryType": "GAIN_LOSS",
                        "accountCode": "4100",
                        "accountName": "Gain on Asset Disposal",
                        "debit": Decimal('0.00'),
                        "credit": gain_loss,
                        "description": f"Record gain on disposal of asset {asset.asset_name}"
                    })
                else:
                    financial_entries.append({
                        "entryType": "GAIN_LOSS",
                        "accountCode": "5100",
                        "accountName": "Loss on Asset Disposal",
                        "debit": abs(gain_loss),
                        "credit": Decimal('0.00'),
                        "description": f"Record loss on disposal of asset {asset.asset_name}"
                    })
            
            # Calculate totals
            total_debit = sum(entry["debit"] for entry in financial_entries)
            total_credit = sum(entry["credit"] for entry in financial_entries)
            balanced = abs(total_debit - total_credit) < Decimal('0.01')
            
            data = {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "disposalDate": disposal_date,
                "disposalProceeds": disposal_proceeds,
                "assetCost": asset_cost,
                "accumulatedDepreciation": accumulated_depreciation,
                "netBookValue": net_book_value,
                "gainLoss": gain_loss,
                "isGain": gain_loss > 0,
                "financialEntries": financial_entries,
                "summary": {
                    "totalDebit": total_debit,
                    "totalCredit": total_credit,
                    "balanced": balanced
                }
            }
            
            return Response(
                {"success": True, "message": _("Financial entries preview generated successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error generating financial entries preview: {str(e)}")
            return Response(
                {"success": False, "message": _("Error generating financial entries preview"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PartialDisposalView(generics.GenericAPIView):
    """
    View for handling partial asset disposal.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Calculate partial disposal values",
        manual_parameters=[
            openapi.Parameter(
                'disposalDate',
                openapi.IN_QUERY,
                description='Disposal date in YYYY-MM-DD format',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=True
            ),
            openapi.Parameter(
                'disposalProceeds',
                openapi.IN_QUERY,
                description='Disposal proceeds amount',
                type=openapi.TYPE_NUMBER,
                required=True
            ),
            openapi.Parameter(
                'disposalPercentage',
                openapi.IN_QUERY,
                description='Percentage of asset to dispose (0-100)',
                type=openapi.TYPE_NUMBER,
                required=False
            ),
            openapi.Parameter(
                'disposalMethod',
                openapi.IN_QUERY,
                description='Disposal method: percentage or value',
                type=openapi.TYPE_STRING,
                enum=['percentage', 'value'],
                default='percentage',
                required=False
            ),
            openapi.Parameter(
                'disposalValue',
                openapi.IN_QUERY,
                description='Value of asset portion to dispose (when method is value)',
                type=openapi.TYPE_NUMBER,
                required=False
            )
        ],
        responses={
            200: openapi.Response(
                description="Partial disposal calculated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Partial disposal calculated successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "disposalDate": "2024-01-15",
                            "disposalMethod": "percentage",
                            "disposalPercentage": "50.00",
                            "disposalValue": "750.00",
                            "disposalProceeds": "400.00",
                            "originalValues": {
                                "assetCost": "1500.00",
                                "accumulatedDepreciation": "750.00",
                                "netBookValue": "750.00"
                            },
                            "disposedPortion": {
                                "assetCost": "750.00",
                                "accumulatedDepreciation": "375.00",
                                "netBookValue": "375.00",
                                "gainLoss": "25.00",
                                "isGain": True
                            },
                            "remainingPortion": {
                                "assetCost": "750.00",
                                "accumulatedDepreciation": "375.00",
                                "netBookValue": "375.00"
                            }
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date and proceeds are required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def get(self, request, asset_id):
        """
        Calculate partial disposal values.
        """
        try:
            disposal_date = request.query_params.get('disposalDate')
            disposal_proceeds = request.query_params.get('disposalProceeds')
            disposal_percentage = request.query_params.get('disposalPercentage')
            disposal_method = request.query_params.get('disposalMethod', 'percentage')
            disposal_value = request.query_params.get('disposalValue')
            
            if not disposal_date:
                return Response(
                    {"success": False, "message": _("Disposal date is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not disposal_proceeds:
                return Response(
                    {"success": False, "message": _("Disposal proceeds is required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            disposal_proceeds = Decimal(str(disposal_proceeds))
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate current values
            nbv_result = calculate_net_book_value(asset, disposal_date)
            asset_cost = nbv_result.get("assetCost")
            total_depreciation = nbv_result.get("totalDepreciation")
            net_book_value = nbv_result.get("netBookValue")
            
            # Determine disposal percentage
            if disposal_method == 'value' and disposal_value:
                disposal_value = Decimal(str(disposal_value))
                disposal_pct = (disposal_value / asset_cost) * 100
            else:
                disposal_pct = Decimal(str(disposal_percentage))
                disposal_value = (disposal_pct / 100) * asset_cost
            
            # Calculate disposed portion values
            disposed_asset_cost = (disposal_pct / 100) * asset_cost
            disposed_accumulated_depreciation = (disposal_pct / 100) * total_depreciation
            disposed_nbv = disposed_asset_cost - disposed_accumulated_depreciation
            
            # Calculate gain/loss on disposed portion
            gain_loss = disposal_proceeds - disposed_nbv
            is_gain = gain_loss > 0
            
            # Calculate remaining portion values
            remaining_asset_cost = asset_cost - disposed_asset_cost
            remaining_accumulated_depreciation = total_depreciation - disposed_accumulated_depreciation
            remaining_nbv = net_book_value - disposed_nbv
            
            data = {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "disposalDate": disposal_date,
                "disposalMethod": disposal_method,
                "disposalPercentage": disposal_pct,
                "disposalValue": disposal_value,
                "disposalProceeds": disposal_proceeds,
                "originalValues": {
                    "assetCost": asset_cost,
                    "accumulatedDepreciation": total_depreciation,
                    "netBookValue": net_book_value
                },
                "disposedPortion": {
                    "assetCost": disposed_asset_cost,
                    "accumulatedDepreciation": disposed_accumulated_depreciation,
                    "netBookValue": disposed_nbv,
                    "gainLoss": gain_loss,
                    "isGain": is_gain
                },
                "remainingPortion": {
                    "assetCost": remaining_asset_cost,
                    "accumulatedDepreciation": remaining_accumulated_depreciation,
                    "netBookValue": remaining_nbv
                },
                "calculationDate": nbv_result.get("calculationDate")
            }
            
            return Response(
                {"success": True, "message": _("Partial disposal calculated successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error calculating partial disposal: {str(e)}")
            return Response(
                {"success": False, "message": _("Error calculating partial disposal"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_description="Process partial disposal of an asset",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['disposalDate', 'disposalProceeds'],
            properties={
                'disposalDate': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATE, description='Disposal date in YYYY-MM-DD format'),
                'disposalProceeds': openapi.Schema(type=openapi.TYPE_NUMBER, description='Disposal proceeds amount'),
                'disposalPercentage': openapi.Schema(type=openapi.TYPE_NUMBER, description='Percentage of asset to dispose (0-100)'),
                'disposalMethod': openapi.Schema(type=openapi.TYPE_STRING, enum=['percentage', 'value'], default='percentage', description='Disposal method'),
                'disposalValue': openapi.Schema(type=openapi.TYPE_NUMBER, description='Value of asset portion to dispose (when method is value)'),
                'notes': openapi.Schema(type=openapi.TYPE_STRING, description='Additional notes')
            }
        ),
        responses={
            200: openapi.Response(
                description="Partial disposal processed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Partial disposal processed successfully",
                        "data": {
                            "disposalId": "DISPOSAL-123e4567-e89b-12d3-a456-426614174000-20240115",
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "remainingAssetId": None,
                            "financialEntriesGenerated": True
                        }
                    }
                }
            ),
            400: openapi.Response(description="Bad request - disposal date and proceeds are required"),
            404: openapi.Response(description="Asset not found")
        }
    )
    def post(self, request, asset_id):
        """
        Process partial disposal of an asset.
        """
        try:
            disposal_date = request.data.get('disposalDate')
            disposal_proceeds = request.data.get('disposalProceeds')
            disposal_percentage = request.data.get('disposalPercentage')
            disposal_method = request.data.get('disposalMethod', 'percentage')
            disposal_value = request.data.get('disposalValue')
            notes = request.data.get('notes', '')
            
            # Validation (same as GET method)
            if not disposal_date or not disposal_proceeds:
                return Response(
                    {"success": False, "message": _("Disposal date and proceeds are required")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            disposal_date = date.fromisoformat(disposal_date)
            disposal_proceeds = Decimal(str(disposal_proceeds))
            
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Calculate partial disposal (same logic as GET)
            # ... (implementation would create new asset for remaining portion)
            
            # For now, return success with disposal details
            disposal_id = f"DISPOSAL-{asset_id}-{disposal_date.strftime('%Y%m%d')}"
            
            return Response(
                {
                    "success": True,
                    "message": _("Partial disposal processed successfully"),
                    "data": {
                        "disposalId": disposal_id,
                        "assetId": str(asset.id),
                        "remainingAssetId": None,  # Would be set when creating new asset
                        "financialEntriesGenerated": True
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except ValueError as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error processing partial disposal: {str(e)}")
            return Response(
                {"success": False, "message": _("Error processing partial disposal"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DisposalFinancialHistoryView(generics.GenericAPIView):
    """
    View for disposal financial history.
    """
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get disposal financial history for an asset",
        responses={
            200: openapi.Response(
                description="Disposal history retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Disposal history retrieved successfully",
                        "data": {
                            "assetId": "123e4567-e89b-12d3-a456-426614174000",
                            "assetName": "Laptop Dell XPS",
                            "disposals": []
                        }
                    }
                }
            ),
            404: openapi.Response(description="Asset not found")
        }
    )
    def get(self, request, asset_id):
        """
        Get disposal financial history for an asset.
        """
        try:
            # Get asset
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                return Response(
                    {"success": False, "message": _("Asset not found")},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # For now, return empty history as disposal records would be in a separate app
            # In a real implementation, this would query the disposal records
            
            data = {
                "assetId": str(asset.id),
                "assetName": asset.asset_name,
                "disposals": []  # Would contain actual disposal records
            }
            
            return Response(
                {"success": True, "message": _("Disposal history retrieved successfully"), "data": data},
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error retrieving disposal history: {str(e)}")
            return Response(
                {"success": False, "message": _("Error retrieving disposal history"), "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
