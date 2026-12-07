"""
API views for the assets app.
"""

from django.db import models
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import generics
from django_filters.rest_framework import DjangoFilterBackend
# from django.db import models, transaction  # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction


from apps.core.company_context import get_current_company_id

from simple_history.utils import update_change_reason

from apps.core.permissions.role_permissions import (
    HasManufacturerPermission,
    IsAuthenticated
)

from apps.assets.manufacturers.models import Manufacturer
from apps.assets.manufacturers.serializers import ManufacturerSerializer, ManufacturerMobileListSerializer, ManufacturerMobileDropdownSerializer, ManufacturerWebDropdownSerializer

from apps.core.utils.mixins import DeleteModelMixin
from apps.core.serializers.history import ModelHistorySerializer
from apps.core.pagination import StandardResultsSetPagination
from apps.assets.filters import ManufacturerFilter
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)


class ManufacturerListCreateView(generics.ListCreateAPIView):
    """
    List all manufacturers or create a new one.
    """

    table_config_name = "manufacturer"
    permission_classes = [HasManufacturerPermission]
    serializer_class = ManufacturerSerializer
    queryset = Manufacturer.objects.select_related(
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    filterset_class = ManufacturerFilter
    ordering_fields = ["name", "description", "website", "contact_email", "contact_phone", "created_at"]

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset


    def create(self, request, *args, **kwargs):

        data = request.data

        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data['company'] = company_id
        print("data", data)

        serializer = ManufacturerSerializer(
            data=data,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            serializer.save()
            
            # Return the role data
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if dropdown:
                serializer = ManufacturerMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = ManufacturerMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = ManufacturerWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

class ManufacturerDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a manufacturer.
    """

    permission_classes = [HasManufacturerPermission]
    serializer_class = ManufacturerSerializer
    queryset = Manufacturer.objects.all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    def update(self, request, *args, **kwargs):
        """
        Update an existing manufacturer.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        change_reason = request.data.get("change_reason")

        with transaction.atomic():
            self.perform_update(serializer)

            if change_reason:
                update_change_reason(instance, change_reason)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a manufacturer after checking and removing all references.
        """
        manufacturer = self.get_object()

        # Block the delete while an active workflow template condition references the
        # manufacturer, or one of its models (deleting it also deletes its models).
        # Checked before any reference clean-up so nothing is changed when blocked.
        from apps.master.models import Model
        from apps.workflows.models import WorkflowCondition

        template_names = WorkflowCondition.referencing_template_names(
            [manufacturer.id], field_names=['manufacturer']
        )
        if template_names:
            return Response(
                {'detail': (
                    'Cannot delete this manufacturer because it is used in the conditions of '
                    f'workflow template(s): {", ".join(template_names)}. '
                    'Remove it from those conditions first.'
                )},
                status=status.HTTP_400_BAD_REQUEST
            )

        manufacturer_models = Model.objects.filter(manufacturer=manufacturer, is_deleted=False)
        model_template_names = WorkflowCondition.referencing_template_names(
            manufacturer_models.values_list('id', flat=True), field_names=['model']
        )
        if model_template_names:
            return Response(
                {'detail': (
                    'Cannot delete this manufacturer because its models are used in the conditions of '
                    f'workflow template(s): {", ".join(model_template_names)}. '
                    'Remove them from those conditions first.'
                )},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():
                # Check and handle Asset references
                from apps.assets.models import Asset
                assets_with_manufacturer = Asset.objects.filter(manufacturer=manufacturer)
                if assets_with_manufacturer.exists():
                    assets_with_manufacturer.update(manufacturer=None)

                # Check and handle Model references
                from apps.workflows.models_transaction import WorkflowTransaction
                models_with_manufacturer = Model.objects.filter(manufacturer=manufacturer)
                if models_with_manufacturer.exists():
                    # Delete all references for each model before soft deleting
                    for model in models_with_manufacturer:
                        # Remove Asset references to this model
                        Asset.objects.filter(model=model).update(model=None)

                        # Remove WorkflowTransaction references to this model
                        model_workflow_transactions = WorkflowTransaction.objects.filter(
                            models.Q(form_data__model=str(model.id)) |
                            models.Q(form_data_snapshot__model=str(model.id))
                        )
                        for wt in model_workflow_transactions:
                            if wt.form_data and wt.form_data.get('model') == str(model.id):
                                wt.form_data['model'] = None
                            if wt.form_data_snapshot and wt.form_data_snapshot.get('model') == str(model.id):
                                wt.form_data_snapshot['model'] = None
                            wt.save()

                    # Soft delete all models
                    models_with_manufacturer.update(is_deleted=True)

                # Check and handle WorkflowTransaction form_data references
                workflow_transactions = WorkflowTransaction.objects.filter(
                    models.Q(form_data__manufacturer=str(manufacturer.id)) |
                    models.Q(form_data_snapshot__manufacturer=str(manufacturer.id))
                )
                for wt in workflow_transactions:
                    if wt.form_data and wt.form_data.get('manufacturer') == str(manufacturer.id):
                        wt.form_data['manufacturer'] = None
                    if wt.form_data_snapshot and wt.form_data_snapshot.get('manufacturer') == str(manufacturer.id):
                        wt.form_data_snapshot['manufacturer'] = None
                    wt.save()

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete manufacturer: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class ManufacturerHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for a manufacturer.
    """

    permission_classes = [HasManufacturerPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the manufacturer change history.
        """

        manufacturer_id = request.query_params.get('id')

        if manufacturer_id:
            manufacturer = get_object_or_404(Manufacturer, id=manufacturer_id)
            history_records = manufacturer.history.all()
        else:
            history_records = Manufacturer.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=ManufacturerSerializer)
        return Response(serializer.data)
    

# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class ManufacturerDropdownListView(generics.ListAPIView):
    """
    List all manufacturers for dropdowns.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ManufacturerSerializer
    queryset = Manufacturer.objects.select_related(
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    filterset_class = ManufacturerFilter
    search_fields = ["name", "description"]
    ordering_fields = ["name", "description", "website", "contact_email", "contact_phone", "created_at"]

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)
        if client == 'mobile' and view == 'short':
            return ManufacturerMobileDropdownSerializer
        else:
            return ManufacturerWebDropdownSerializer
        

