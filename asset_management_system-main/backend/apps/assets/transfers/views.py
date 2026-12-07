"""
API views for asset transfers.
"""

from rest_framework import viewsets, generics, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from django_filters.rest_framework import DjangoFilterBackend
from django.utils.translation import gettext_lazy as _
from drf_yasg.utils import swagger_auto_schema
from django.db.models import Prefetch


from apps.custom_forms.utils import wrap_mobile_schema_response

from apps.core.permissions.role_permissions import (
    IsAuthenticated,
    HasAssetTransferPermission,
    )
from apps.core.filters import (
    OpenTransferAssetFilterBackend,
    OpenDisposalAssetFilterBackend,
    ActiveMovementActivityAssetFilterBackend,
)
from apps.core.permissions.role_access import (
        RoleTransferAccessFilterBackend,
        )
from apps.assets.transfers.models import (
    AssetTransferHistory,
    AssetTransferRequest,
    AssetTransferRequestDetail,
    # AssetTransferDocument,
    TransferStatus,
    TrackingType
)
from apps.documents.models import Document
from apps.rfid.models import Vehicle, MovementSession
from apps.rfid.serializers import VehicleAvailabilitySerializer, MovementSessionSerializer
from django.contrib.contenttypes.models import ContentType
from apps.assets.transfers.serializers import (
    AssetTransferHistorySerializer,
    AssetTransferRequestSerializer,
    # AssetTransferDocumentSerializer,
    AssetTransferRequestMobileListSerializer,
    AssetTransferRequestListSerializer,
    AssetTransferListSerializer
)
from apps.users.serializers import UserDropDownSerializer
from apps.assets.transfers.filters import AssetTransferRequestFilter, AssetTransferListFilter
from apps.core.pagination import StandardResultsSetPagination
from apps.users.models import User, RoleLocationAccess, UserRoleAssignment, Role
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)

from apps.core.storage.utils import handle_documents_from_request
from apps.multi_tenancy import transaction
from apps.assets.transfers.workflow_triggers import AssetTransferWorkflowTrigger
from apps.assets.transfers.workflow_handlers import AssetTransferApprovalHandler
from apps.assets.transfers.services.transfer_status_automation_service import TransferStatusAutomationService
from apps.workflows.services.workflow_template_service import WorkflowTemplateService
from apps.workflows.enums import EntityType, EventType
from apps.core.utils.helper import parse_data_object
from apps.assets.views import AssetListCreateView

import logging
logger = logging.getLogger(__name__)


class TransferableAssetView(AssetListCreateView):
    """
    Dedicated asset-selection endpoint for creating a new asset transfer.

    Inherits AssetListCreateView's list()/queryset/serializer-switching/
    pagination/search/ordering/filterset unchanged (same listing API asset
    selection already relies on elsewhere) and only adds 3 extra filter
    backends on top: assets already mid-transfer, mid-disposal, or tied to
    an open movement-tracked Activity are excluded up front so they're
    never offered as selectable in the first place ("prevention"), instead
    of only being rejected at submission time by TransferValidationService
    ("cure"). Read-only - asset creation belongs on AssetListCreateView
    itself, not here.
    """
    http_method_names = ['get', 'head', 'options']

    def get_filter_backends(self):
        return super().get_filter_backends() + [
            OpenTransferAssetFilterBackend,
            OpenDisposalAssetFilterBackend,
            ActiveMovementActivityAssetFilterBackend,
        ]

class AssetTransferRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for CRUD operations on asset transfer requests.
    Supports filtering by status, location, date range, and more.
    """
    serializer_class = AssetTransferRequestSerializer
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]
    filter_backends = [
        RoleTransferAccessFilterBackend,
        DjangoFilterBackend,
        filters.OrderingFilter,
        filters.SearchFilter
    ]
    filterset_class = AssetTransferRequestFilter
    search_fields = ['id', 'comments']
    ordering_fields = [
        'asset_name', 'asset_tag', 'manufacturer__name', 'model__name',
        'serial_number', 'from_location', 'to_location', 'target_custodian',
        'vehicle', 'created_at', 'completed_at', 'status'
    ]
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):

        if self.action == 'retrieve':
            queryset = AssetTransferRequest.objects.all().order_by('-created_at').select_related(
                'to_location',
                'target_custodian', 
                'target_department', 
                'vehicle',
                'workflow_instance',
                'workflow_instance__workflow_template',
                'workflow_instance__initiator',
                'created_by'
            ).prefetch_related(
                # Optimize details with all nested relationships
                Prefetch(
                    'details',
                    queryset=AssetTransferRequestDetail.objects.select_related(
                        'asset',
                        'asset__asset_category',
                        'asset__asset_status', 
                        'asset__asset_condition',
                        'asset__location',
                        'asset__department',
                        'asset__assigned_to',
                        'asset__manufacturer',
                        'asset__model',
                        'asset__parent_asset',
                        "asset__financial_info",
                        "asset__purchase_info__vendor",

                        'from_location',
                        'current_custodian',
                        'current_department',
                    ).prefetch_related(
                        "asset__warranties__warranty_vendor",
                        "asset__warranties__amc_vendor",
                        # Add asset related ones if used in serializer
                    )
                ),                
                # Generic relation prefetch - assumes Notification uses DocumentModelMixin
                Prefetch(
                    'documents',
                    queryset=Document.objects.select_related('content_type').all()
                )
            )
        elif self.action == 'list':
            queryset = AssetTransferRequest.objects.all().order_by('-created_at').select_related(
                'to_location',
                'target_custodian', 
                'target_department', 
                'vehicle',
                'workflow_instance',
                'created_by'
            ).prefetch_related(
                'details__asset',
                'details__from_location',
                'details__current_custodian',
                'details__current_department',
            )   
        else:
            queryset = AssetTransferRequest.objects.all().order_by('-created_at')

        return queryset.distinct()
    
    def get_serializer_class(self): 
        """ Override get_serializer_class to handle dynamic fields based on action. """

        if self.action == 'list':
            return AssetTransferRequestListSerializer
        
        return super().get_serializer_class()

    def create(self, request, *args, **kwargs):
        """
        Create a new transfer or trigger workflow if matching template exists.

        With workflow: Returns 202 ACCEPTED
        Without workflow: Auto-approves and returns 201 CREATED
        """
        # Handle documents from request
        document_ids = handle_documents_from_request(request, 'documents', 'document_ids')
        if document_ids is not None:
            request.data['document_ids'] = document_ids

        # Validate data with serializer
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Parse validated data to JSON
        transfer_data = parse_data_object(serializer.validated_data.copy())

        # Find matching workflow templates
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.ASSET_TRANSFER,
            event_type=EventType.CREATE,
            user=request.user,
            form_data=transfer_data
        )

        if matching_template:
            # Ensure user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to create a transfer with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Create transfer in DRAFT status
            with transaction.atomic():
                transfer_request = AssetTransferApprovalHandler.create_entity(
                    transfer_data, request.user
                )

                # Permit generation happens in AssetTransferApprovalHandler.approve_entity,
                # once the workflow actually approves this transfer - not here at creation.
                result = AssetTransferWorkflowTrigger.trigger_workflow(
                    transfer_request, request.user
                )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            # No workflow template - create and auto-approve
            with transaction.atomic():
                transfer_request = AssetTransferApprovalHandler.create_entity(
                    transfer_data, request.user
                )

                # Auto-approve without workflow - this is also where the permit
                # gets generated, in AssetTransferApprovalHandler.approve_entity.
                AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

            response_serializer = self.get_serializer(transfer_request)
            headers = self.get_success_headers(response_serializer.data)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """
        Cancel a transfer request.
        """
        transfer_request = self.get_object()
        
        # Check if the request can be cancelled
        if transfer_request.status not in [TransferStatus.DRAFT, TransferStatus.PENDING]:
            return Response(
                {"detail": "Only draft or pending transfer requests can be cancelled."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update the status to cancelled
        transfer_request.status = TransferStatus.CANCELLED
        transfer_request.save()
        
        serializer = self.get_serializer(transfer_request)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit(self, request, pk=None):
        """
        Submit a transfer request for approval. on_workflow_triggered links the
        workflow instance and moves the request to PENDING on success.
        """
        transfer_request = self.get_object()

        if transfer_request.status != TransferStatus.DRAFT:
            return Response(
                {"detail": "Only draft transfer requests can be submitted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        AssetTransferWorkflowTrigger.trigger_workflow(transfer_request, request.user)

        serializer = self.get_serializer(transfer_request)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='update-status')
    def update_status(self, request, pk=None):
        """
        Manually update a transfer's status to any valid next status.
        get_object() applies this viewset's own permission and role-based
        access filtering, same as every other action here. For force-
        closing a movement-tracked transfer's checkout/checkin step
        specifically, prefer the dedicated force_checkout/force_checkin
        actions below - they validate the precondition and require a
        comment themselves instead of trusting the caller to pass one.
        """
        transfer_request = self.get_object()

        new_status = request.data.get('new_status')
        comments = request.data.get('comments')

        if not new_status:
            raise ValidationError("new_status parameter is required.")

        updated_transfer = TransferStatusAutomationService.update_transfer_status(
            transfer_id=transfer_request.id,
            new_status=new_status,
            user=request.user,
            comments=comments,
        )

        serializer = self.get_serializer(updated_transfer)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='force-checkout')
    def force_checkout(self, request, pk=None):
        """
        Force-close the checkout step (APPROVED -> CHECKED_OUT) when the
        RFID exit scan never came through. Requires a comment - validated
        in TransferStatusAutomationService.force_checkout, along with the
        transfer actually being APPROVED and movement-tracked.
        """
        transfer_request = self.get_object()
        comments = request.data.get('comments')

        updated_transfer = TransferStatusAutomationService.force_checkout(
            transfer_id=transfer_request.id,
            user=request.user,
            comments=comments,
        )

        serializer = self.get_serializer(updated_transfer)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='force-checkin')
    def force_checkin(self, request, pk=None):
        """
        Force-close the check-in step (CHECKED_OUT -> CHECKED_IN) when the
        RFID entry scan never came through - also completes the transfer,
        same as a real checkin does. Requires a comment - validated in
        TransferStatusAutomationService.force_checkin, along with the
        transfer actually being CHECKED_OUT and movement-tracked.
        """
        transfer_request = self.get_object()
        comments = request.data.get('comments')

        updated_transfer = TransferStatusAutomationService.force_checkin(
            transfer_id=transfer_request.id,
            user=request.user,
            comments=comments,
        )

        serializer = self.get_serializer(updated_transfer)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='movement-sessions')
    def movement_sessions(self, request, pk=None):
        """
        The RFID checkin/checkout audit trail for this transfer - every
        MovementSession recorded against it (including force-closed
        steps), newest first. Backs the Movement Sessions sub-card on the
        transfer detail page; replaces the removed AssetMovement/
        VehicleMovement history endpoints (see the TODO(rfid-cleanup)
        notes in apps.rfid.views).
        """
        transfer_request = self.get_object()
        content_type = ContentType.objects.get_for_model(AssetTransferRequest)
        sessions = MovementSession.objects.filter(
            entity_type=content_type, entity_id=transfer_request.id,
        ).select_related(
            'asset', 'vehicle', 'reader', 'reader__location', 'force_closed_by',
        ).order_by('-created_at')

        serializer = MovementSessionSerializer(sessions, many=True)
        return Response(serializer.data)

    def list(self, request, *args, **kwargs):
        """
        List asset transfer with optional filtering by company.
        """
        client = request.headers.get('requesting-client', None)

        # Apply filters and get queryset
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            serializer = AssetTransferRequestMobileListSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve a transfer request. For mobile clients the response is
        wrapped as {data, schema}.
        """
        client = request.headers.get('requesting-client', None)
        if client == 'mobile':
            instance = self.get_object()
            serializer = AssetTransferRequestMobileListSerializer(instance, context=self.get_serializer_context())
            return Response(wrap_mobile_schema_response(serializer.data, AssetTransferRequest))
        return super().retrieve(request, *args, **kwargs)


class AssetTransferListView(generics.ListAPIView):
    serializer_class = AssetTransferListSerializer
    permission_classes = [HasAssetTransferPermission]
    table_config_name = "asset_transfer"
    filter_backends = [
        RoleTransferAccessFilterBackend,
        DjangoFilterBackend,
        filters.OrderingFilter,
        filters.SearchFilter
    ]
    filterset_class = AssetTransferListFilter
    search_fields = ['asset__asset_tag', 'asset__asset_name', 'transfer_request__comments']
    ordering_fields = [
        # Asset identity
        'asset__asset_tag',
        'asset__asset_name',
        'asset__serial_number',
        # Asset relations
        'asset__asset_category__name',
        'asset__asset_status__name',
        'asset__purchase_value',
        # Source
        'from_location__name',
        'current_custodian__first_name',
        'current_department__name',
        # Destination
        'transfer_request__to_location__name',
        'transfer_request__target_custodian__first_name',
        'transfer_request__target_department__name',
        # Request meta
        'transfer_request__status',
        'transfer_request__created_at',
        'transfer_request__completed_at',
        'transfer_request__transfer_cost',
    ]
    ordering = ['-transfer_request__created_at']
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        """
        cf=true  — runtime table-config filter/ordering path.
        cf=false — legacy DjangoFilterBackend / OrderingFilter path.
        """
        if self.request.query_params.get("cf") == "true":
            return [
                RoleTransferAccessFilterBackend,
                RuntimeDjangoFilterBackend,
                RuntimeOrderingBackend,
                CustomFieldFilterBackend,
                CustomFieldOrderingBackend,
            ]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_queryset(self):
        return AssetTransferRequestDetail.objects.all().order_by(
            '-transfer_request__created_at'
        ).select_related(
            'asset',
            'asset__asset_category',
            'asset__asset_status',
            'asset__asset_condition',
            'asset__location',
            'asset__department',
            'asset__assigned_to',
            'asset__manufacturer',
            'asset__model',
            'asset__parent_asset',
            'asset__created_by',
            'asset__updated_by',
            'asset__financial_info',
            'asset__purchase_info',
            'asset__purchase_info__vendor',
            'from_location',
            'current_custodian',
            'current_department',
            'transfer_request__to_location',
            'transfer_request__target_custodian', 
            'transfer_request__target_department', 
            'transfer_request__vehicle',
            'transfer_request__workflow_instance',
            'transfer_request__created_by'
        ).prefetch_related(
            "asset__warranties",
            "asset__warranties__warranty_vendor",
            "asset__warranties__amc_vendor",
        )


class AssetTransferHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for retrieving transfer history.
    """
    serializer_class = AssetTransferHistorySerializer
    queryset = AssetTransferHistory.objects.all().order_by('-created_at')
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.OrderingFilter,
        filters.SearchFilter
    ]
    filterset_fields = ['asset', 'from_location', 'to_location', 'created_by']
    search_fields = ['asset__asset_tag', 'asset__asset_name', 'comments']
    ordering_fields = ['transfer_date', 'created_at']
    ordering = ['-transfer_date']
    pagination_class = StandardResultsSetPagination


class ATTargetCustodianDropdownView(generics.ListAPIView):

    """
    API view for retrieving list of custodians for asset transfer target custodian dropdown.
    """
    serializer_class = UserDropDownSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
        ]
    search_fields = ['username', 'first_name', 'last_name']

    def get_queryset(self):
        """
        request query params:
            - location_id: Filter users based on access to a specific location
            - department_id: Filter users based on access to a specific department
        
        1. get the location_id and filter the RoleLocationAccess
        2. Based on the Filter the UserRoleAssignment and from there get the users 
        """
        location_id = self.request.GET.get('location_id')
        department_id = self.request.GET.get('department_id')

        queryset = User.objects.filter(is_active=True)

        user_ids = []
        if location_id:
            role_ids = list(RoleLocationAccess.objects.filter(
                location_id=location_id,
            ).values_list('role_id', flat=True))

            # Additionally add admin role ids to the existing role_ids to ensure admins are included in the dropdown
            # becoz admins should have access to all locations and departments, so they should be included regardless of the filters applied
            admin_role_ids = list(Role.objects.filter(role_type__in=['admin', 'owner']).values_list('id', flat=True))
            role_ids.extend(admin_role_ids)

            user_ids = UserRoleAssignment.objects.filter(
                role_id__in=role_ids
            ).values_list('user_id', flat=True)
        
        # Based on feeback from raj uncomment the below code.
        # if department_id:
        #     queryset = queryset.filter(department_id=department_id)

        queryset = queryset.filter(id__in=user_ids)

        return queryset.order_by('first_name', 'last_name', 'username').distinct()


class VehicleAvailabilityView(APIView):
    """
    API endpoint for checking vehicle availability for transfer.
    """
    permission_classes = [IsAuthenticated, HasAssetTransferPermission]
    
    @swagger_auto_schema(
        operation_description="Check if a vehicle is available for transfer",
        responses={
            200: VehicleAvailabilitySerializer,
            404: "Vehicle not found"
        }
    )
    def get(self, request, vehicle_id):
        """
        Check if a vehicle is available for transfer.
        """
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Vehicle not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if vehicle is associated with any active transfer
        active_transfer = AssetTransferRequest.objects.filter(
            vehicle=vehicle,
            status__in=[
                TransferStatus.PENDING,
                TransferStatus.APPROVED,
            ],
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE
        ).first()
        
        availability = {
            'vehicle_id': vehicle.id,
            'available': active_transfer is None,
            'active_transfer': active_transfer
        }
        
        serializer = VehicleAvailabilitySerializer(availability)
        return Response(serializer.data)
