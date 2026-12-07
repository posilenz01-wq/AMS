"""
API views for asset transfer validation.
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.permissions.role_permissions import HasAssetTransferPermission
from apps.assets.transfers.services.transfer_validation_service import TransferValidationService


class AssetRfidCompatibilityView(APIView):
    """
    API view for checking if assets have RFID tags assigned.
    """
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]
    
    @swagger_auto_schema(
        operation_description="Check if assets have RFID tags assigned",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['asset_ids'],
            properties={
                'asset_ids': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID),
                    description="List of asset IDs to check"
                )
            }
        ),
        responses={
            200: openapi.Response(
                description="RFID compatibility check results",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'compatible': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'assets_without_rfid': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    'id': openapi.Schema(type=openapi.TYPE_STRING),
                                    'name': openapi.Schema(type=openapi.TYPE_STRING),
                                    'tag': openapi.Schema(type=openapi.TYPE_STRING)
                                }
                            )
                        )
                    }
                )
            ),
            400: "Bad Request"
        }
    )
    def post(self, request):
        """
        Check if assets have RFID tags assigned.
        """
        asset_ids = request.data.get('asset_ids', [])
        
        if not asset_ids:
            return Response(
                {'error': 'Asset IDs are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result = TransferValidationService.check_asset_rfid_compatibility(asset_ids)
        
        if 'error' in result:
            return Response(
                {'error': result['error']},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(result)


class LocationReaderAvailabilityView(APIView):
    """
    API view for checking if a location has RFID readers.
    """
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]
    
    @swagger_auto_schema(
        operation_description="Check if a location has RFID readers",
        manual_parameters=[
            openapi.Parameter(
                'reader_type',
                openapi.IN_QUERY,
                description="Filter by reader type (ENTRY, EXIT, OTHER)",
                type=openapi.TYPE_STRING,
                required=False
            )
        ],
        responses={
            200: openapi.Response(
                description="Reader availability check results",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'location_id': openapi.Schema(type=openapi.TYPE_STRING),
                        'location_name': openapi.Schema(type=openapi.TYPE_STRING),
                        'has_readers': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'readers': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    'id': openapi.Schema(type=openapi.TYPE_STRING),
                                    'name': openapi.Schema(type=openapi.TYPE_STRING),
                                    'reader_type': openapi.Schema(type=openapi.TYPE_STRING)
                                }
                            )
                        ),
                        'reader_count': openapi.Schema(type=openapi.TYPE_INTEGER)
                    }
                )
            ),
            404: "Location not found"
        }
    )
    def get(self, request, location_id):
        """
        Check if a location has RFID readers.
        """
        reader_type = request.query_params.get('reader_type')
        
        result = TransferValidationService.check_location_reader_availability(location_id, reader_type)
        
        if 'error' in result:
            return Response(
                {'error': result['error']},
                status=status.HTTP_404_NOT_FOUND if 'not found' in result['error'] else status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(result)