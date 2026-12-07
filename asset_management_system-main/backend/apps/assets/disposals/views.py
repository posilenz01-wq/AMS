"""
Views for asset disposals.
"""

import logging
# from django.db import transaction  # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.assets.filters import AssetFilter
from rest_framework import viewsets, status, filters, serializers, generics
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.permissions.role_access import RoleLocationAccessFilterBackend, RoleCategoryAccessFilterBackend, RoleStatusVisibilityFilterBackend, RoleDepartmentAccessFilterBackend, RoleDisposalAccessFilterBackend
from apps.core.filters import (
    OpenTransferAssetFilterBackend,
    OpenDisposalAssetFilterBackend,
    ActiveMovementActivityAssetFilterBackend,
)

from apps.assets.models import Asset
from apps.assets.views import AssetListCreateView
from apps.assets.disposals.models import AssetDisposalRequest, DisposalStatus
from apps.assets.disposals.serializers import (
    AssetDisposalRequestSerializer,
    AssetDisposalRequestListSerializer,
    AssetDisposalRequestMobileSerializer,
    AssetDisposalRequestMobileListSerializer,
    AssetDisposalListSerializer
)
from apps.assets.disposals.models import AssetDisposalRequestDetail
from apps.assets.disposals.filters import AssetDisposalRequestFilter, AssetDisposalListFilter

from apps.core.permissions.role_permissions import IsAuthenticated, HasAssetDisposalPermission
from apps.core.storage.utils import handle_documents_from_request
from apps.core.pagination import StandardResultsSetPagination
from apps.core.utils.helper import convert_level1_payload_to_json
from django.db.models import Prefetch
from apps.assets.disposals.workflow_triggers import AssetDisposalWorkflowTrigger
from apps.assets.disposals.workflow_handlers import AssetDisposalApprovalHandler
from apps.custom_forms.utils import wrap_mobile_schema_response
from apps.table_config.services.runtime_backends import (
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)


logger = logging.getLogger(__name__)


class AssetDisposalRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for asset disposal requests.
    """
    permission_classes = [IsAuthenticated, HasAssetDisposalPermission]
    serializer_class = AssetDisposalRequestSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [RoleDisposalAccessFilterBackend, DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = AssetDisposalRequestFilter
    search_fields = ["details__asset__asset_name", "details__asset__asset_tag"]
    ordering_fields = [
        "details__asset__asset_name",
        "details__asset__asset_tag",
        "details__asset__asset_category__name",
        "details__asset__location__name",
        "details__asset__department__name",
        "details__disposal_date",
        "details__reason",
        "created_by__first_name",
        "created_at",
        "status"
    ]

    def get_queryset(self):

        if self.action == 'retrieve':
            queryset = AssetDisposalRequest.objects.select_related(
                    'created_by',
                    'workflow_instance',
                    'workflow_instance__workflow_template',
                    'workflow_instance__initiator',
                ).prefetch_related(
                    # Optimize details with all nested relationships
                    Prefetch(
                        'details',
                        queryset=AssetDisposalRequestDetail.objects.select_related(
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
                        ).prefetch_related(
                            'documents',
                            "asset__warranties__warranty_vendor",
                            "asset__warranties__amc_vendor",
                            # Add asset related ones if used in serializer
                        )
                    ),
                ).all().order_by('-created_at')
        
        elif self.action == 'list':

            queryset = AssetDisposalRequest.objects.select_related(
                    'created_by',
                    'workflow_instance',
                ).prefetch_related(
                    # Optimize details with all nested relationships
                    Prefetch(
                        'details',
                        queryset=AssetDisposalRequestDetail.objects.select_related(
                            'asset',
                        )
                    ),
                ).all().order_by('-created_at')
        
        else:
            queryset = AssetDisposalRequest.objects.all().order_by('-created_at')

        return queryset.distinct()
        
    def get_serializer_class(self):
        
        if self.action == 'list':
            return AssetDisposalRequestListSerializer
        
        return super().get_serializer_class()


    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            serializer = AssetDisposalRequestMobileListSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve a single disposal request with mobile client support.
        For mobile clients the response is wrapped as {data, schema}.
        """
        instance = self.get_object()
        client = request.headers.get('requesting-client', None)

        if client == 'mobile':
            serializer = AssetDisposalRequestMobileSerializer(instance, context={'request': request})
            return Response(wrap_mobile_schema_response(serializer.data, AssetDisposalRequest))

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):
        """
        Create a new disposal request and set the created_by field.
        Automatically trigger workflow for approval.
        """
        try:

            with transaction.atomic():

                # Save using the already-validated serializer to avoid re-validating
                # validated_data (which contains model instances, not raw UUIDs)
                # AssetDisposalApprovalHandler.create_entity() also uses the same serializer, so this ensures consistency
                disposal_request = serializer.save(created_by=self.request.user, status=DisposalStatus.DRAFT)

                # Automatically trigger workflow for approval
                # Trigger the workflow
                result = AssetDisposalWorkflowTrigger.trigger_workflow(disposal_request, self.request.user)
                
                if not result.get('success', False):
                    logger.error(f"Failed to trigger workflow for disposal request {disposal_request.id}: {result.get('message')}")

                    # If workflow triggering failed, auto process the disposal request
                    # Permit is generated inside approve_entity
                    AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)

                else:
                    logger.info(f"Successfully triggered workflow for disposal request {disposal_request.id}")
                    # Update the status to pending
                    disposal_request.status = DisposalStatus.PENDING
                    disposal_request.save(update_fields=['status'])
                
        except Exception as e:
            logger.error(f"Error triggering workflow for disposal request: {str(e)}")
            # If an exception occurred, revert to draft status    
            raise serializers.ValidationError(f"Failed to create disposal request: {str(e)}")
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit(self, request, pk=None):
        """
        Submit the disposal request for approval.
        """
        disposal_request = self.get_object()
        
        with transaction.atomic():

            # Check if the disposal request is in draft status
            if disposal_request.status != DisposalStatus.DRAFT:
                return Response(
                    {"detail": _("Only draft disposal requests can be submitted.")},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Trigger workflow if needed
            result = AssetDisposalWorkflowTrigger.trigger_workflow(disposal_request, request.user)
            
            if result.get('success', False):
                
                # Update the status to pending
                disposal_request.status = DisposalStatus.PENDING
                disposal_request.save(update_fields=['status'])
                
                return Response(
                    {"detail": _("Disposal request submitted for approval.")},
                    status=status.HTTP_200_OK
                )
                
            return Response(
                    {"detail": _("Failed to submit disposal request for approval.")},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

    def create(self, request, *args, **kwargs):

        # Handle the documents from request object and pass to request payload
        # Enumerate the details and handle their documents

        # sub nodes make it a bit tricky here
        request_data = convert_level1_payload_to_json(request.data.dict() if hasattr(request.data, 'dict') else request.data)
        details = request_data.get("details", [])

        for idx, detail in enumerate(details):
            document_ids = handle_documents_from_request(
                request, f'detail_documents_{idx}', 'document_ids', data=detail
            )
            if document_ids is not None:
                details[idx]['document_ids'] = document_ids

        if hasattr(request.data, '_mutable'):
            was_mutable = request.data._mutable
            request.data._mutable = True
            request.data['details'] = details
            request.data._mutable = was_mutable

        # Include all converted fields in serializer_data
        serializer_data = request_data
        serializer_data['details']= details

        #  pass into the serializar and call the perform_create
        serializer = self.get_serializer(data=serializer_data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        
    
    def partial_update(self, request, *args, **kwargs):

        # Handle the documents from request object and pass to request payload
        # Enumerate the details and handle their documents

        # sub nodes make it a bit tricky here
        request_data = convert_level1_payload_to_json(request.data.dict() if hasattr(request.data, 'dict') else request.data)
        details = request_data.get("details", [])
        
        for idx, detail in enumerate(details):
            document_ids = handle_documents_from_request(
                request, f'detail_documents_{idx}', 'document_ids', data=detail
            )
            if document_ids is not None:
                details[idx]['document_ids'] = document_ids

        if hasattr(request.data, '_mutable'):
            was_mutable = request.data._mutable
            request.data._mutable = True
            request.data['details'] = details
            request.data._mutable = was_mutable

        # Include all converted fields in serializer_data
        serializer_data = request_data
        serializer_data['details']= details

        #  pass into the serializar and call the perform_update
        serializer = self.get_serializer(self.get_object(), data=serializer_data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(serializer.data)


class AssetDisposalListView(generics.ListAPIView):
    """
    List view for asset disposal details with schema-driven table configuration.
    Similar to AssetTransferListView pattern.
    """
    permission_classes = [HasAssetDisposalPermission]
    serializer_class = AssetDisposalListSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [RoleDisposalAccessFilterBackend, DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = AssetDisposalListFilter
    search_fields = ["asset__asset_name", "asset__asset_tag"]
    table_config_name = "asset_disposal"
    ordering_fields = [
        # Asset identity
        "asset__asset_tag",
        "asset__asset_name",
        "asset__serial_number",
        # Asset relations
        "asset__asset_category__name",
        "asset__location__name",
        "asset__department__name",
        "asset__asset_status__name",
        "asset__asset_condition__name",
        "asset__manufacturer__name",
        "asset__model__name",
        # Asset financials
        "asset__purchase_value",
        "asset__current_value",
        "asset__purchase_date",
        # Disposal fields
        "disposal_date",
        "sold_value",
        "calculated_depreciation_value",
        "reason",
        # Request meta
        "asset_disposal_request__created_by__first_name",
        "asset_disposal_request__status",
        "asset_disposal_request__created_at",
    ]
    ordering = ['-asset_disposal_request__created_at']

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [
                RoleDisposalAccessFilterBackend,
                filters.SearchFilter,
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
        return AssetDisposalRequestDetail.objects.all().order_by(
            '-asset_disposal_request__created_at'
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

            'asset_disposal_request',
            'asset_disposal_request__created_by',
        ).prefetch_related(
            "asset__warranties",
            "asset__warranties__warranty_vendor",
            "asset__warranties__amc_vendor",
        )


class DisposalReasonsDropdownView(generics.ListAPIView):
    """
    API view to get unique disposal reasons for dropdown filtering.
    """
    permission_classes = [HasAssetDisposalPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ['reason']

    def get_queryset(self):
        """
        Get unique disposal reasons, excluding null and empty values.
        """
        return AssetDisposalRequestDetail.objects.values_list('reason', flat=True).distinct().exclude(
            reason__isnull=True
        ).exclude(reason='').order_by('reason')

    def list(self, request, *args, **kwargs):
        """
        Return paginated list of unique disposal reasons formatted for dropdown.
        """
        queryset = self.filter_queryset(self.get_queryset())
        
        # Paginate the queryset using DRF's built-in pagination
        page = self.paginate_queryset(queryset)
        
        # Format as dropdown options
        if page is not None:
            results = [{'id': reason, 'name': reason} for reason in page]
            return self.get_paginated_response(results)
        
        # If no pagination, return all results
        results = [{'id': reason, 'name': reason} for reason in queryset]
        return Response(results)


class DisposalStatusesDropdownView(generics.ListAPIView):
    """
    API view to get unique disposal statuses for dropdown filtering.
    """
    permission_classes = [HasAssetDisposalPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ['status']

    def get_queryset(self):
        """
        Get unique disposal statuses, excluding null and empty values.
        """
        return AssetDisposalRequest.objects.values_list('status', flat=True).distinct().exclude(
            status__isnull=True
        ).exclude(status='').order_by('status')

    def list(self, request, *args, **kwargs):
        """
        Return paginated list of unique disposal statuses formatted for dropdown.
        """
        queryset = self.filter_queryset(self.get_queryset())
        
        # Paginate the queryset using DRF's built-in pagination
        page = self.paginate_queryset(queryset)
        
        # Format as dropdown options with proper labels
        if page is not None:
            results = [{'id': s, 'name': get_status_label(s)} for s in page]
            return self.get_paginated_response(results)
        
        results = [{'id': s, 'name': get_status_label(s)} for s in queryset]
        return Response(results)


class DisposableAssetView(AssetListCreateView):
    """
    Dedicated asset-selection endpoint for creating a new asset disposal
    request - mirrors TransferableAssetView exactly, not
    SchedulableAssetDropdownView: the disposal creation form's picker
    (AssetTableSelector) is a full data table showing category/location/
    department/status columns, so it needs AssetListCreateView's
    list()/queryset/serializer-switching (AssetListSerializer, with
    category/location/department/status detail) rather than
    AssetDropdownListView's lightweight AssetWebDropdownSerializer
    (id/asset_tag/asset_name only) - the schedule asset picker can get away
    with the lightweight dropdown serializer because it's a plain
    id/name Autocomplete, not a table.

    Inherits AssetListCreateView's list()/queryset/serializer-switching/
    pagination/search/ordering/filterset unchanged and only adds 3 extra
    filter backends on top: assets already mid-transfer, already awaiting
    disposal, or tied to an open movement-tracked Activity are excluded up
    front so they're never offered as selectable in the first place.
    Read-only - asset creation belongs on AssetListCreateView itself, not
    here.
    """
    http_method_names = ['get', 'head', 'options']

    def get_filter_backends(self):
        return super().get_filter_backends() + [
            OpenTransferAssetFilterBackend,
            OpenDisposalAssetFilterBackend,
            ActiveMovementActivityAssetFilterBackend,
        ]


def get_status_label(status: str) -> str:
    """Helper function to get status label"""
    status_map = {
        DisposalStatus.DRAFT:     'Draft',
        DisposalStatus.PENDING:   'Pending',
        DisposalStatus.APPROVED:  'Approved',
        DisposalStatus.REJECTED:  'Rejected',
        DisposalStatus.COMPLETED: 'Completed',
        DisposalStatus.CANCELLED: 'Cancelled',
    }
    return status_map.get(status, status)
