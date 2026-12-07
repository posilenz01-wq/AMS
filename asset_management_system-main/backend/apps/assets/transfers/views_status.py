"""
API views for asset transfer status automation.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.permissions.role_permissions import HasAssetTransferPermission
from apps.assets.transfers.services.transfer_status_automation_service import TransferStatusAutomationService


class TransferStatusFlowView(APIView):
    """
    API view for retrieving the status flow for asset transfers.
    """
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]

    @swagger_auto_schema(
        operation_description="Get the configured status flow for asset transfers",
        responses={
            200: openapi.Response(
                description="Status flow information",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    additionalProperties=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'next_statuses': openapi.Schema(
                                type=openapi.TYPE_ARRAY,
                                items=openapi.Schema(type=openapi.TYPE_STRING)
                            ),
                            'rfid_triggered': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                            'description': openapi.Schema(type=openapi.TYPE_STRING)
                        }
                    )
                )
            )
        }
    )
    def get(self, request):
        """
        Get the configured status flow for asset transfers.
        """
        status_flow = TransferStatusAutomationService.get_status_flow()

        # Convert status flow to serializable format
        serializable_flow = {}
        for status_key, status_info in status_flow.items():
            serializable_flow[status_key] = {
                'next_statuses': status_info['next_statuses'],
                'rfid_triggered': status_info['rfid_triggered'],
                'description': status_info['description']
            }

        return Response(serializable_flow)
