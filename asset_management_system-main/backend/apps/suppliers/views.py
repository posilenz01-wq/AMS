"""
API views for the reporting app.
"""
import math

from django.db import models, transaction
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.viewsets import generics
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from simple_history.utils import update_change_reason
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

from apps.suppliers.models import Supplier
from apps.suppliers.filters import SupplierFilter
from apps.suppliers.serializers import (
    SupplierSerializer,
    SupplierMobileDropdownSerializer,
    SupplierWebDropdownSerializer,
    SupplierMobileListSerializer
)
from apps.core.permissions.role_permissions import HasSupplierPermission, IsAuthenticated
from apps.core.serializers.history import ModelHistorySerializer
from apps.core.utils.mixins import DeleteModelMixin
from apps.core.pagination import StandardResultsSetPagination
from apps.core.company_context import get_current_company_id
from apps.workflows.enums import EntityType, EventType

# Workflow condition field names that hold a supplier id. On the Asset entity the
# supplier fields are nested, so conditions store the dotted path; the flat names
# are kept for any older conditions.
SUPPLIER_CONDITION_FIELDS = (
    'purchase_info.vendor',
    'warranties[*].warranty_vendor',
    'warranties[*].amc_vendor',
    'vendor',
    'warranty_vendor',
    'amc_vendor',
)



class SupplierListCreateView(generics.ListCreateAPIView):
    """
    List all suppliers or create a new one.

    GET: List suppliers with filtering options
    POST: Create a new supplier
    """

    table_config_name = "supplier"
    permission_classes = [HasSupplierPermission]
    queryset = Supplier.objects.select_related(
            "created_by",
            "updated_by",
        ).prefetch_related(
            "purchased_assets"
        ).filter(is_deleted=False).order_by('-created_at')
    serializer_class = SupplierSerializer
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]
    filterset_class = SupplierFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def create(self, request, *args, **kwargs):
        """
        Create a new supplier or trigger a workflow if a matching template exists.
        """
        # The frontend never sends a company; without this, the serializer's
        # name-uniqueness check silently no-ops (it's gated on `company`
        # being present) and duplicate supplier names are created unchecked.
        company_id = get_current_company_id()
        if company_id:
            request.data['company'] = company_id

        # Get the serializer with the request data
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Convert validated_data to a JSON-serializable format
        supplier_data = serializer.validated_data.copy()

                # Replace company object with its ID
        if 'company' in supplier_data and supplier_data['company']:
            supplier_data['company'] = str(supplier_data['company'].id)

        # Find matching workflow templates with conditions
        from apps.workflows.services.workflow_template_service import WorkflowTemplateService
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='supplier',
            event_type=EventType.CREATE,
            user=request.user,
            form_data=supplier_data
        )

        if matching_template:
            # Trigger workflow instead of creating supplier
            from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to create a supplier with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_supplier_workflow(
                event_type=EventType.CREATE,
                supplier_data=supplier_data,
                user=request.user,
                ref_obj_class=Supplier
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Proceed with normal supplier creation
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def list(self, request, *args, **kwargs):
        """
        List suppliers with pagination.
        """
        client = request.headers.get('requesting-client', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'
        view = request.headers.get('view', None)
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = SupplierMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = SupplierMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = SupplierWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class SupplierDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a supplier.

    GET: Retrieve supplier details
    PUT: Update a supplier
    DELETE: Delete a supplier
    """

    permission_classes = [HasSupplierPermission]
    serializer_class = SupplierSerializer
    queryset = Supplier.objects.all().order_by('-created_at')
    lookup_field = "pk"
    lookup_url_kwarg = "supplierId"

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def update(self, request, *args, **kwargs):
        """
        Update an existing supplier or trigger a workflow if a matching template exists.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        # Get the serializer with the request data
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        supplier_id = self.kwargs.get("supplierId")

        # Convert validated_data to a JSON-serializable format
        supplier_data = serializer.validated_data.copy()

                # Replace company object with its ID
        if 'company' in supplier_data and supplier_data['company']:
            supplier_data['company'] = str(supplier_data['company'].id)

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        supplier_data['change_reason'] = change_reason


        # Find matching workflow templates with conditions
        from apps.workflows.services.workflow_template_service import WorkflowTemplateService
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='supplier',
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=supplier_data
        )

        if matching_template:
            # Trigger workflow instead of updating supplier
            from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update an existing supplier with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_supplier_workflow(
                event_type='update',
                supplier_data=supplier_data,
                supplier_id=supplier_id,
                user=request.user,
                reference_object=instance,
                ref_obj_class=Supplier
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Proceed with normal supplier updation
            with transaction.atomic():
                self.perform_update(serializer)

                if change_reason:
                    update_change_reason(instance, change_reason)

                return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a supplier after checking and removing all references.
        """
        supplier = self.get_object()

        # Block the delete while an active workflow template condition references the
        # supplier (EQUALS / NOT_EQUALS / IN / NOT_IN). Checked before any reference
        # clean-up so nothing is changed when blocked.
        from apps.workflows.models import WorkflowCondition
        template_names = WorkflowCondition.referencing_template_names(
            [supplier.id], field_names=SUPPLIER_CONDITION_FIELDS
        )
        if template_names:
            return Response(
                {'detail': (
                    'Cannot delete this supplier because it is used in the conditions of '
                    f'workflow template(s): {", ".join(template_names)}. '
                    'Remove it from those conditions first.'
                )},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():
                # Check and handle AssetPurchaseInfo references
                from apps.assets.purchase_info.models import AssetPurchaseInfo
                purchase_infos_with_supplier = AssetPurchaseInfo.objects.filter(vendor=supplier)
                if purchase_infos_with_supplier.exists():
                    purchase_infos_with_supplier.update(vendor=None)

                # Check and handle AssetWarranty references
                from apps.assets.warranties.models import AssetWarranty
                warranties_with_supplier = AssetWarranty.objects.filter(
                    models.Q(warranty_vendor=supplier) | models.Q(amc_vendor=supplier)
                )
                if warranties_with_supplier.exists():
                    warranties_with_supplier.update(warranty_vendor=None, amc_vendor=None)

                # Check and handle SupplierAssetCategory references
                from apps.suppliers.models import SupplierAssetCategory
                supplier_categories = SupplierAssetCategory.objects.filter(supplier=supplier)
                if supplier_categories.exists():
                    supplier_categories.delete()

                # Check and handle WorkflowTransaction form_data references
                from apps.workflows.models_transaction import WorkflowTransaction
                workflow_transactions = WorkflowTransaction.objects.filter(
                    models.Q(form_data__vendor=str(supplier.id)) |
                    models.Q(form_data_snapshot__vendor=str(supplier.id)) |
                    models.Q(form_data__warranty_vendor=str(supplier.id)) |
                    models.Q(form_data_snapshot__warranty_vendor=str(supplier.id)) |
                    models.Q(form_data__amc_vendor=str(supplier.id)) |
                    models.Q(form_data_snapshot__amc_vendor=str(supplier.id))
                )
                for wt in workflow_transactions:
                    if wt.form_data:
                        if wt.form_data.get('vendor') == str(supplier.id):
                            wt.form_data['vendor'] = None
                        if wt.form_data.get('warranty_vendor') == str(supplier.id):
                            wt.form_data['warranty_vendor'] = None
                        if wt.form_data.get('amc_vendor') == str(supplier.id):
                            wt.form_data['amc_vendor'] = None
                    if wt.form_data_snapshot:
                        if wt.form_data_snapshot.get('vendor') == str(supplier.id):
                            wt.form_data_snapshot['vendor'] = None
                        if wt.form_data_snapshot.get('warranty_vendor') == str(supplier.id):
                            wt.form_data_snapshot['warranty_vendor'] = None
                        if wt.form_data_snapshot.get('amc_vendor') == str(supplier.id):
                            wt.form_data_snapshot['amc_vendor'] = None
                    wt.save()

                # Proceed with soft deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete supplier: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class SupplierHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for all suppliers or specific supplier by ID.
    """

    permission_classes = [HasSupplierPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the supplier history.
        """

        supplier_id = request.query_params.get('id')

        if supplier_id:
            supplier = get_object_or_404(Supplier, id=supplier_id)
            history_records = supplier.history.all()
        else:
            history_records = Supplier.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=SupplierSerializer)
        return Response(serializer.data)



# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class SupplierDropdownListView(generics.ListAPIView):
    """
    View to provide a dropdown list of suppliers for frontend use.
    """

    permission_classes = [IsAuthenticated]
    queryset = Supplier.objects.select_related(
            "created_by",
            "updated_by",
        ).prefetch_related(
            "purchased_assets"
        ).filter(is_deleted=False).order_by('-created_at')
    serializer_class = SupplierSerializer
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]
    filterset_class = SupplierFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            return SupplierMobileDropdownSerializer
        else:
            return SupplierWebDropdownSerializer