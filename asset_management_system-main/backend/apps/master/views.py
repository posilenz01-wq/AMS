"""
API views for the master app.
"""

import logging
from rest_framework import generics, filters
from rest_framework.response import Response
from rest_framework import viewsets
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from django.forms.models import model_to_dict
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models    # Overided by the multi_tenancy.transaction module
from django.db.models import Q    # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from django.core.exceptions import BadRequest
from django.utils.translation import gettext_lazy as _

from django.shortcuts import get_object_or_404
from simple_history.utils import update_change_reason
from django.db.models import Count, Prefetch

from apps.assets.filters import AssetFilter
from apps.core.company_context import get_current_company_id
from apps.core.filters import DisposedAssetFilterBackend

from apps.core.permissions.role_permissions import (
    IsAdminUser,
    IsAuthenticated,
    HasSitePermission,
    HasLocationPermission,
    HasAssetPermission,
    HasAssetConditionPermission,
    HasAssetStatusPermission,
    HasActivityTypePermission,
    HasModelPermission,
    HasChecklistTemplatePermission,
    HasUserGroupPermission,
    HasCostTemplatePermission
)
from apps.workflows.enums import EntityType, EventType
from apps.master.models import (
    Model,
    Country,
    State,
    Site,
    Location,
    AssetCondition,
    AssetStatus,
    ActivityType,
    LocationType
)
from apps.assets.models import Asset
from apps.custom_forms.utils import wrap_mobile_schema_response
from apps.master.serializers import (
    ModelSerializer,
    CountrySerializer,
    StateSerializer,
    SiteSerializer,
    SiteMobileListSerializer,
    LocationSerializer,
    AssetConditionSerializer,
    AssetConditionMobileListSerializer,
    AssetConditionMobileDropdownSerializer,
    AssetConditionWebDropdownSerializer,
    AssetStatusSerializer,
    AssetStatusMobileListSerializer,
    AssetStatusMobileDropdownSerializer,
    AssetStatusWebDropdownSerializer,
    ActivityTypeSerializer,
    ActivityTypeMobileDropdownSerializer,
    ActivityTypeWebDropdownSerializer,
    LocationMobileListSerializer,
    LocationMobileDetailSerializer
)
from apps.assets.serializers import AssetSerializer
from apps.core.permissions.role_access import (
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        )

from apps.master.filters import ActivityTypeFilter
from apps.schedule.models import (
    Schedule,
    UserGroup, UserGroupMember,
    CostTemplate, CostTemplateItem,
    ChecklistTemplate, ChecklistTemplateItem,
)

from apps.master.serializers import (
    UserGroupSerializer, UserGroupMemberSerializer,
    UserGroupMobileDropdownSerializer, UserGroupWebDropdownSerializer,
    CostTemplateSerializer, CostTemplateItemSerializer,
    CostTemplateMobileDropdownSerializer, CostTemplateWebDropdownSerializer,
    ChecklistTemplateSerializer, ChecklistTemplateItemSerializer,
    ChecklistTemplateMobileDropdownSerializer, ChecklistTemplateWebDropdownSerializer,
    ModelMobileListSerializer,
    ModelMobileDropdownSerializer, ModelWebDropdownSerializer,
    SiteMobileDropdownSerializer, SiteWebDropdownSerializer,
    LocationMobileDropdownSerializer, LocationWebDropdownSerializer
)
from apps.core.utils.mixins import DeleteModelMixin
from apps.core.serializers.history import ModelHistorySerializer
from apps.core.pagination import StandardResultsSetPagination
from apps.core.utils.helper import parse_data_object
from apps.workflows.services.workflow_template_service import WorkflowTemplateService
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
from apps.workflows.models import WorkflowCondition
from apps.workflows.models_transaction import WorkflowTransaction
from django.contrib.auth import get_user_model
from apps.users.models import RoleLocationAccess
from apps.master.filters import (
    CountryFilter,
    StateFilter,
    SiteFilter,
    LocationFilter,
    ModelFilter,
    AssetConditionFilter,
    AssetStatusFilter,
    ChecklistTemplateFilter,
    UserGroupFilter,
    CostTemplateFilter,
)
from apps.master.validators import validate_location
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)

logger = logging.getLogger(__name__)

class ModelListCreateView(generics.ListCreateAPIView):
    """
    List all models or create a new one.
    """

    table_config_name = "equipment_model"
    permission_classes = [HasModelPermission]
    serializer_class = ModelSerializer
    queryset = Model.objects.select_related(
        'manufacturer',
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code", "manufacturer__name", "created_at"]
    filterset_class = ModelFilter
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = ModelMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = ModelMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = ModelWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class ModelDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a model.
    """

    permission_classes = [HasModelPermission]
    serializer_class = ModelSerializer
    queryset = Model.objects.select_related(
        'manufacturer',
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def update(self, request, *args, **kwargs):
        """
        Update an existing model.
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
        Delete a model after checking and removing all references.
        """
        model_instance = self.get_object()

        # Block the delete while an active workflow template condition references the
        # model (EQUALS / NOT_EQUALS / IN / NOT_IN). Checked before any reference
        # clean-up so nothing is changed when blocked.
        template_names = WorkflowCondition.referencing_template_names(
            [model_instance.id], field_names=['model']
        )
        if template_names:
            return Response(
                {'detail': (
                    'Cannot delete this model because it is used in the conditions of '
                    f'workflow template(s): {", ".join(template_names)}. '
                    'Remove it from those conditions first.'
                )},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():
                # Check and handle Asset references
                assets_with_model = Asset.objects.filter(model=model_instance)
                if assets_with_model.exists():
                    assets_with_model.update(model=None)

                # Check and handle WorkflowTransaction form_data references
                workflow_transactions = WorkflowTransaction.objects.filter(
                    models.Q(form_data__model=str(model_instance.id)) |
                    models.Q(form_data_snapshot__model=str(model_instance.id))
                )
                for wt in workflow_transactions:
                    if wt.form_data and wt.form_data.get('model') == str(model_instance.id):
                        wt.form_data['model'] = None
                    if wt.form_data_snapshot and wt.form_data_snapshot.get('model') == str(model_instance.id):
                        wt.form_data_snapshot['model'] = None
                    wt.save()

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete model: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class ModelHistoryAPIView(generics.RetrieveAPIView):
    """
    Get the change history for a model.
    """

    permission_classes = [HasModelPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the model change history.
        """

        model_id = request.query_params.get('id')

        if model_id:
            model = get_object_or_404(Model, id=model_id)
            history_records = model.history.all()
        else:
            history_records = Model.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=ModelSerializer)
        return Response(serializer.data)


class CountryListCreateView(generics.ListAPIView):
    """
    List all countries or create a new one.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = CountrySerializer
    queryset = Country.objects.all()
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = CountryFilter
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code"]
    pagination_class = StandardResultsSetPagination


class CountryDetailView(generics.RetrieveAPIView):
    """
    Retrieve, update or delete a country.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = CountrySerializer
    queryset = Country.objects.all()
    pagination_class = StandardResultsSetPagination


class StateListCreateView(generics.ListAPIView):
    """
    List all states
    """

    permission_classes = [IsAuthenticated]
    serializer_class = StateSerializer
    queryset = State.objects.select_related(
        'country'
    ).all()
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = StateFilter
    search_fields = ["name", "code"]
    ordering_fields = ["name", "country__name"]
    pagination_class = StandardResultsSetPagination

    def create(self, request, *args, **kwargs):
        """
        Create a new state or trigger a workflow if a matching template exists.
        """

        raise BadRequest("Direct state creation is not allowed. Please use the ISO fixtures to load states.")


class StateDetailView(generics.RetrieveAPIView):
    """
    Retrieve, update or delete a state.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = StateSerializer
    queryset = State.objects.select_related(
        'country'
    ).all()
    pagination_class = StandardResultsSetPagination


class SiteListCreateView(generics.ListCreateAPIView):
    """
    List all sites or create a new one.

    When creating a site, the system checks if there's a matching workflow template.
    If a matching template exists, a workflow transaction is created but the site is not created yet.
    The site will be created only after the workflow is approved.
    """

    table_config_name = "site"
    permission_classes = [HasSitePermission]
    serializer_class = SiteSerializer
    queryset = Site.objects.select_related(
        'state',
        'state__country',
        'company',
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',       
    ).prefetch_related(
        'locations'
    ).all().order_by('-created_at').annotate(
        location_count=Count('locations', filter=Q(locations__is_deleted=False))
    )
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = SiteFilter
    search_fields = ["name", "address_line1", "city", "zip_code"]
    ordering_fields = ["name", "city", "zip_code", "country__name", "state__name", "created_at"]
    pagination_class = StandardResultsSetPagination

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
        Create a new site or trigger a workflow if a matching template exists.
        """
        company_id = get_current_company_id()
        if company_id:
            request.data['company'] = company_id

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        site_data = serializer.validated_data.copy()

        if 'company' in site_data and site_data['company']:
            site_data['company'] = str(site_data['company'].id)
        if 'country' in site_data and site_data['country']:
            site_data['country'] = str(site_data['country'].id)
        if 'state' in site_data and site_data['state']:
            site_data['state'] = str(site_data['state'].id)

        # Check if there's a matching workflow template
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='site',
            event_type=EventType.CREATE,
            user=request.user,
            form_data=site_data
        )

        if matching_template:

            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to create a site with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            result = WorkflowTriggerService.trigger_site_workflow(
                event_type=EventType.CREATE,
                site_data=site_data,
                user=request.user,
                ref_obj_class=Site
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = SiteMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = SiteMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = SiteWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

class SiteDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a site.
    """

    permission_classes = [HasSitePermission]
    serializer_class = SiteSerializer
    queryset = Site.objects.select_related(
        'state',
        'state__country',
        'company',
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).prefetch_related(
        'locations'
    ).all().order_by('-created_at')
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def update(self, request, *args, **kwargs):
        """
        Update an existing site or trigger a workflow if a matching template exists.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        site_id = self.kwargs.get("pk")

        site_data = serializer.validated_data.copy()

        if 'company' in site_data and site_data['company']:
            site_data['company'] = str(site_data['company'].id)
        if 'country' in site_data and site_data['country']:
            site_data['country'] = str(site_data['country'].id)
        if 'state' in site_data and site_data['state']:
            site_data['state'] = str(site_data['state'].id)

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        site_data['change_reason'] = change_reason

        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='site',
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=site_data
        )

        if matching_template:

            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update a site with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            result = WorkflowTriggerService.trigger_site_workflow(
                event_type=EventType.UPDATE,
                site_data=site_data,
                user=request.user,
                reference_object=instance,
                ref_obj_class=Site
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            with transaction.atomic():
                self.perform_update(serializer)

                if change_reason:
                    update_change_reason(instance, change_reason)

                return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a site after checking if it's referenced by active locations.
        """
        site = self.get_object()

        try:
            with transaction.atomic():
                # Check if site is already deleted
                if site.is_deleted:
                    return Response(
                        {'error': f'Site {site.name} is already deleted.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if site is referenced by active locations
                if Location.objects.filter(site=site).exists():
                    return Response(
                        {'error': f'Cannot delete site {site.name} that is referenced by active locations'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion using soft-delete mixin
                return DeleteModelMixin.destroy(self, request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete site: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class SiteHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for a site.
    """

    permission_classes = [HasSitePermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the site change history.
        """

        site_id = request.query_params.get('id')

        if site_id:
            site = get_object_or_404(Site, id=site_id)
            history_records = site.history.all()
        else:
            history_records = Site.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=SiteSerializer)
        return Response(serializer.data)


class LocationListCreateView(generics.ListCreateAPIView):
    """
    List all locations or create a new one.
    
    When creating a location, the system checks if there's a matching workflow template.
    If a matching template exists, a workflow transaction is created but the location is not created yet.
    The location will be created only after the workflow is approved.
    """
    table_config_name = "location"
    serializer_class = LocationSerializer
    permission_classes = [HasLocationPermission]
    pagination_class = StandardResultsSetPagination
    filterset_class = LocationFilter
    search_fields = ["name", "description"]
    ordering_fields = [
        "name", "description", "location_type", "site__name", "parent_location__name",
        "location_hierarchy", "created_at", "level", "lft", "tree_id",
        "child_count", "asset_count"
    ]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend, CustomFieldFilterBackend, CustomFieldOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset
    
    def get_queryset(self):
        qs = Location.objects.select_related(
            'site',
            'site__state',
            'site__country',
            'site__created_by',
            'site__updated_by',
            'parent_location',
            'created_by',
            'updated_by',
        ).prefetch_related(
            'child_locations',
        ).filter(is_deleted=False).annotate(
            child_count=Count('child_locations', filter=Q(child_locations__is_deleted=False)),
            asset_count=Count('assets', distinct=True)
        ).order_by('-created_at')

        # Only prefetch tree when explicitly requested
        if self.request.query_params.get("include_tree") == "true":
            qs = qs.prefetch_related(
                Prefetch(
                    "child_locations",
                    queryset=Location.objects.filter(is_deleted=False),
                    to_attr="prefetched_children"
                )
            )

        return qs
    
        
    def create(self, request, *args, **kwargs):
        """
        Create a new location or trigger a workflow if a matching template exists.
        """
        # Get the serializer with the request data
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Convert validated_data to a JSON-serializable format
        location_data = parse_data_object(serializer.validated_data.copy())

        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.LOCATION,
            event_type=EventType.CREATE,
            user=request.user,
            form_data=location_data
        )

        if matching_template:
            # Ensure user is authenticated before triggering workflow
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to create a location with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Trigger workflow instead of creating location
            result = WorkflowTriggerService.trigger_location_workflow(
                event_type=EventType.CREATE,
                location_data=location_data,
                user=request.user,
                ref_obj_class=Location,
            )
            
            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            from apps.master.workflow_handlers import LocationWorkflowHandler
            location = LocationWorkflowHandler.create_entity(location_data, request.user)
            response_serializer = self.get_serializer(location)
            headers = self.get_success_headers(response_serializer.data)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        
    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'
        include_tree = request.query_params.get('include_tree', 'false').lower() == 'true'
        
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        serializer_context = self.get_serializer_context()  
        
        
        if client == 'mobile':
            if view == 'short':
                serializer = LocationMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = LocationMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:    
            serializer = LocationWebDropdownSerializer(data_to_serialize, many=True, context=serializer_context)

        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class LocationDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a location.
    """
    serializer_class = LocationSerializer
    permission_classes = [HasLocationPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    queryset = Location.objects.select_related(
        'site',
        'site__state',
        'site__country',
        'parent_location',
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).prefetch_related(
        Prefetch(
            'child_locations',
            queryset=Location.objects.filter(is_deleted=False),
            to_attr='prefetched_children'
        ),
        'assets'
    ).all().order_by('-created_at')

    filter_backends = [
        RoleLocationAccessFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        if client == 'mobile':
            # Use the mobile detail serializer but keep DRF's standard
            # get_serializer/get_serializer_context flow by delegating
            # to the parent implementation.
            self.serializer_class = LocationMobileDetailSerializer
            response = super().retrieve(request, *args, **kwargs)
            return Response(wrap_mobile_schema_response(response.data, Location), status=response.status_code)
        return super().retrieve(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a location after checking for references.
        """
        instance = self.get_object()

        # Validate the location for deletion
        validate_location(instance)

        # Convert location object to a JSON-serializable format
        location_data = parse_data_object(model_to_dict(instance))

        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.LOCATION,
            event_type=EventType.DELETE,
            user=request.user,
            form_data=location_data
        )

        if matching_template:
            # Ensure user is authenticated before triggering workflow
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update a location with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Trigger workflow instead of deleting location
            result = WorkflowTriggerService.trigger_location_workflow(
                event_type=EventType.DELETE,
                location_data=location_data,
                user=request.user,
                reference_object=instance,
                ref_obj_class=Location,
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            from apps.master.workflow_handlers import LocationWorkflowHandler
            LocationWorkflowHandler.destroy_entity(instance)
            return Response(status=status.HTTP_204_NO_CONTENT)

    def update(self, request, *args, **kwargs):
        """
        Update an existing location or trigger a workflow if a matching template exists.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        # Get the serializer with the request data
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        location_id = self.kwargs.get("pk")

        # # Check if there's a matching workflow template
        # Convert validated_data to a JSON-serializable format
        location_data = parse_data_object(serializer.validated_data.copy())

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        location_data['change_reason'] = change_reason

        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.LOCATION,
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=location_data
        )

        if matching_template:
            # Ensure user is authenticated before triggering workflow
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update a location with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Trigger workflow instead of updating location
            result = WorkflowTriggerService.trigger_location_workflow(
                event_type=EventType.UPDATE,
                location_data=location_data,
                user=request.user,
                reference_object=instance,
                ref_obj_class=Location,
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            from apps.master.workflow_handlers import LocationWorkflowHandler
            location = LocationWorkflowHandler.update_entity(instance, location_data, request.user)
            response_serializer = self.get_serializer(location)
            return Response(response_serializer.data, status=status.HTTP_200_OK)


class LocationHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for a location.
    """

    permission_classes = [HasLocationPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the location change history.
        """

        location_id = request.query_params.get('id')

        if location_id:
            location = get_object_or_404(Location, id=location_id)
            history_records = location.history.all()
        else:
            history_records = Location.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=LocationSerializer)
        return Response(serializer.data)


# ============================================================================
# LOCATION HIERARCHY VIEW (MPTT OPTIMIZED - MAJOR CHANGES)
# ============================================================================

class LocationHierarchyView(APIView):
    """
    Retrieve the location hierarchy for a site.
    COMPLETELY REWRITTEN to use MPTT efficiently.
    """
    permission_classes = [HasLocationPermission]

    def get(self, request):
        site_id = request.query_params.get("site_id")
        root_location_id = request.query_params.get("root_location_id")

        if not site_id:
            return Response(
                {"error": "site_id is required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate site exists
        try:
            site = Site.objects.get(id=site_id)
        except Site.DoesNotExist:
            return Response(
                {"error": "Site not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Build filters
        filters = {"site": site, "is_deleted": False}

        if root_location_id:
            # Start from specific location using MPTT   
            try:
                root_location = Location.objects.get(id=root_location_id, site=site)
                
                # MPTT MAGIC: Get all descendants in ONE query!
                descendants = root_location.get_descendants(include_self=True).filter(**filters)
                
                # Build tree efficiently
                hierarchy = self._build_tree_from_mptt(root_location, descendants)
                return Response(hierarchy)
                
            except Location.DoesNotExist:
                return Response(
                    {"error": "Root location not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            # Get all root locations (buildings)
            root_locations = Location.objects.filter(
                **filters, 
                parent_location__isnull=True  # level=0
            ).order_by('lft')
            
            # Get ALL locations for this site in ONE query
            all_locations = Location.objects.filter(**filters).order_by('tree_id', 'lft')
            
            # Build trees for each root
            hierarchy = []
            for root in root_locations:
                tree = self._build_tree_from_mptt(root, all_locations)
                hierarchy.append(tree)
            
            return Response(hierarchy)

    def _build_tree_from_mptt(self, root, all_locations):
        """
        Build tree using MPTT fields - MUCH MORE EFFICIENT.
        Uses lft/rght boundaries instead of recursive queries.
        """
        serializer = LocationSerializer(root)
        data = serializer.data
        
        # Find immediate children using MPTT
        # Child conditions: 
        # 1. Same tree_id
        # 2. lft > root.lft and rght < root.rght (within boundaries)
        # 3. level = root.level + 1 (immediate children only)
        children = []
        
        for location in all_locations:
            # Skip root itself
            if location.id == root.id:
                continue
            
            # Check if it's an immediate child
            is_child = (
                location.tree_id == root.tree_id and
                location.lft > root.lft and
                location.rght < root.rght and
                location.level == root.level + 1
            )
            
            if is_child:
                # Recursively build subtree
                child_tree = self._build_tree_from_mptt(location, all_locations)
                children.append(child_tree)
        
        data["children"] = children
        return data
    

# ============================================================================
# NEW: MPTT-SPECIFIC VIEWS
# ============================================================================

class LocationAncestorsView(APIView):
    """
    Get all ancestors (parent chain) of a location.
    Example: Desk A → Room 101 → Zone A → Floor 1 → North Wing → Building
    """
    permission_classes = [HasLocationPermission]
    
    def get(self, request, pk):
        try:
            location = Location.objects.get(pk=pk, is_deleted=False)
        except Location.DoesNotExist:
            return Response(
                {"error": "Location not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # MPTT: Get all ancestors in ONE query
        ancestors = location.get_ancestors()
        serializer = LocationSerializer(ancestors, many=True)
        
        return Response({
            "location": LocationSerializer(location).data,
            "ancestors": serializer.data,
            "path": " → ".join([a.name for a in ancestors] + [location.name])
        })


class LocationDescendantsView(APIView):
    """
    Get all descendants of a location.
    Example: Building → All Blocks, Floors, Zones, Rooms, Sub-locations
    """
    permission_classes = [HasLocationPermission]
    
    def get(self, request, pk):
        try:
            location = Location.objects.get(pk=pk, is_deleted=False)
        except Location.DoesNotExist:
            return Response(
                {"error": "Location not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        include_self = request.query_params.get('include_self', 'false').lower() == 'true'
        level_filter = request.query_params.get('level', None)
        
        # MPTT: Get all descendants in ONE query
        descendants = location.get_descendants(include_self=include_self)
        
        # Optional: Filter by level
        if level_filter is not None:
            descendants = descendants.filter(level=int(level_filter))
        
        serializer = LocationSerializer(descendants, many=True)
        
        return Response({
            "location": LocationSerializer(location).data,
            "descendants_count": descendants.count(),
            "descendants": serializer.data
        })


class LocationByLevelView(APIView):
    """
    Get all locations at a specific level.
    Example: level=0 → All Buildings, level=4 → All Rooms
    """
    permission_classes = [HasLocationPermission]
    
    def get(self, request):
        level = request.query_params.get('level')
        site_id = request.query_params.get('site_id')
        
        if level is None:
            return Response(
                {"error": "level parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        filters = {"level": int(level), "is_deleted": False}
        
        if site_id:
            filters["site_id"] = site_id
        
        locations = Location.objects.filter(**filters).select_related(
            'site', 'parent_location'
        ).order_by('tree_id', 'lft')
        
        serializer = LocationSerializer(locations, many=True)
        
        level_names = {
            0: "Buildings",
            1: "Blocks",
            2: "Floors",
            3: "Zones",
            4: "Rooms",
            5: "Sub-locations"
        }
        
        return Response({
            "level": int(level),
            "level_name": level_names.get(int(level), f"Level {level}"),
            "count": locations.count(),
            "locations": serializer.data
        })


class LocationAssetsView(generics.ListAPIView):
    """
    List all assets at a location.
    """


    permission_classes = [HasLocationPermission, HasAssetPermission]
    serializer_class = AssetSerializer
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        DisposedAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = AssetFilter
    pagination_class = StandardResultsSetPagination



class LocationTypeListView(APIView):
    def get(self, request):
        
        return Response([
            {"value": choice.value, "label": choice.label}
            for choice in LocationType
        ])
    
class LocationTypeParentListView(APIView):
    def get(self, request):

        location_type = request.query_params.get('location_type', None)
        
        return Response([
            {"value": choice.value, "label": choice.label}
            for choice in LocationType.get_ascendents(location_type)
        ])


class AssetConditionListCreateView(generics.ListCreateAPIView):
    """
    GET: List all Asset Conditions with custom message.
    POST: Create a new Asset Condition with custom message.
    """
    table_config_name = "asset_condition"
    queryset = AssetCondition.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    serializer_class = AssetConditionSerializer
    # permission_classes = [AllowAny]
    permission_classes = [HasAssetConditionPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = AssetConditionFilter
    search_fields = ["name"]
    ordering_fields = ["name", "description", "created_at"]
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset


    def create(self, request, *args, **kwargs):
        company_id = get_current_company_id()
        if company_id:
            request.data['company'] = company_id

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

    def list(self, request, *args, **kwargs):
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
                serializer = AssetConditionMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = AssetConditionMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = AssetConditionWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class AssetConditionRetrieveUpdateDestroyView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve an Asset Condition by ID with custom message.
    PUT/PATCH: Update an Asset Condition with custom message.
    DELETE: Delete an Asset Condition with custom message.
    """
    queryset = AssetCondition.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    serializer_class = AssetConditionSerializer
    permission_classes = [HasAssetConditionPermission]
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")

        with transaction.atomic():
            self.perform_update(serializer)

            if change_reason:
                update_change_reason(instance, change_reason)

            return Response(
                serializer.data,
                status=status.HTTP_200_OK
            )

    def destroy(self, request, *args, **kwargs):
        """
        Delete an asset condition after checking and removing all references.
        """
        asset_condition_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if asset_condition is referenced by Asset
                if Asset.objects.filter(asset_condition=asset_condition_instance).exists():
                    return Response(
                        {'error': 'Cannot delete asset condition as it is referenced by assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_condition is referenced by WorkflowCondition
                if WorkflowCondition.is_referenced(asset_condition_instance.id, field_names=['asset_condition']):
                    return Response(
                        {'error': 'Cannot delete asset condition as it is referenced by workflow conditions.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_condition is referenced through AuditAsset
                from apps.audits.models import AuditAsset
                if AuditAsset.objects.filter(asset__asset_condition=asset_condition_instance).exists():
                    return Response(
                        {'error': 'Cannot delete asset condition as it is referenced by audit assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_condition is referenced in DetailedAuditConfig conditions JSON field
                from apps.audits.models import DetailedAuditConfig
                if DetailedAuditConfig.objects.filter(conditions__contains=[str(asset_condition_instance.id)]).exists():
                    return Response(
                        {'error': 'Cannot delete asset condition as it is referenced by detailed audit configurations.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete asset condition: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class AssetConditionHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for an asset condition.
    """

    permission_classes = [HasAssetConditionPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the asset condition change history.
        """

        asset_condition_id = request.query_params.get('id')

        if asset_condition_id:
            asset_condition = get_object_or_404(AssetCondition, id=asset_condition_id)
            history_records = asset_condition.history.all()
        else:
            history_records = AssetCondition.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=AssetConditionSerializer)
        return Response(serializer.data)


class AssetStatusViewSet(DeleteModelMixin, viewsets.ModelViewSet):
    """
    ViewSet for managing asset statuses.
    Provides CRUD operations for the AssetStatus model.
    """

    table_config_name = "asset_status"
    queryset = AssetStatus.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    serializer_class = AssetStatusSerializer
    permission_classes = [HasAssetStatusPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "description", "include_in_utilization", "created_at"]
    filterset_class = AssetStatusFilter
    lookup_url_kwarg = "status_id"
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    
    def create(self, request):

        data = request.data

        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data['company'] = company_id

        serializer = AssetStatusSerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )
        
        if serializer.is_valid():
            serializer.save()
            
            # Return the asset_status data
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def update(self, request, status_id, *args, **kwargs):

        partial = kwargs.pop('partial', False)

        # get company id
        company_id = get_current_company_id()

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        asset_status = get_object_or_404(filter_queryset, id=status_id)

        serializer = AssetStatusSerializer(
            asset_status,
            data=request.data,
            partial=partial,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            # Get the change reason from request data
            change_reason = self.request.data.get("change_reason")

            with transaction.atomic():
                serializer.save()

                if change_reason:
                    update_change_reason(asset_status, change_reason)

                return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """
        Delete an asset status after checking and removing all references.
        """
        asset_status_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if asset_status is referenced by Asset
                if Asset.objects.filter(asset_status=asset_status_instance).exists():
                    return Response(
                        {'error': 'Cannot delete asset status as it is referenced by assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_status is referenced by WorkflowCondition
                if WorkflowCondition.is_referenced(asset_status_instance.id, field_names=['asset_status']):
                    return Response(
                        {'error': 'Cannot delete asset status as it is referenced by workflow conditions.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_status is referenced through AuditAsset
                from apps.audits.models import AuditAsset
                if AuditAsset.objects.filter(asset__asset_status=asset_status_instance).exists():
                    return Response(
                        {'error': 'Cannot delete asset status as it is referenced by audit assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_status is referenced in DetailedAuditConfig statuses JSON field
                from apps.audits.models import DetailedAuditConfig
                if DetailedAuditConfig.objects.filter(statuses__contains=[str(asset_status_instance.id)]).exists():
                    return Response(
                        {'error': 'Cannot delete asset status as it is referenced by detailed audit configurations.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete asset status: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'
        view = request.headers.get('view', None)
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset
        
        if client == 'mobile':
            if view == 'short':
                serializer = AssetStatusMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = AssetStatusMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = AssetStatusWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class AssetStatusHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for an asset status.
    """

    permission_classes = [HasAssetStatusPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the asset status change history.
        """

        asset_status_id = request.query_params.get('id')

        if asset_status_id:
            asset_status = get_object_or_404(AssetStatus, id=asset_status_id)
            history_records = asset_status.history.all()
        else:
            history_records = AssetStatus.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=AssetStatusSerializer)
        return Response(serializer.data)


class ActivityTypeView(DeleteModelMixin, viewsets.ModelViewSet):
    """
    Activity Type viewset.
    """

    table_config_name = "activity_type"
    permission_classes = [HasActivityTypePermission]
    serializer_class = ActivityTypeSerializer
    queryset = ActivityType.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    filterset_class = ActivityTypeFilter
    search_fields = ["name", "description"]
    ordering_fields = [
        "name",
        "description",
        "created_at",
        "updated_at",
        "created_by__username",
        "updated_by__username",
    ]

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset
    
    def list(self, request, *args, **kwargs):
        """
        List activity types.
        """

        # placeholder for overriding functionalities

        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """
        Create a new activity type.
        """
        data = request.data.copy()
        
        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data["company"] = company_id
        data['created_by'] = request.user.id

        serializer = ActivityTypeSerializer(
            data=data,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data, 
                status=status.HTTP_201_CREATED, 
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        """
        Update an activity type.
        """

        partial = kwargs.pop("partial", False)

        # get company id
        company_id = get_current_company_id()

        # Force the current company context from the token on update
        request.data["company"] = company_id
        request.data['updated_by'] = request.user.id

        # Get the instance
        instance = self.get_object()

        serializer = ActivityTypeSerializer(
            instance,
            data=request.data,
            partial=partial,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            # Get the change reason from request data
            change_reason = request.data.get("change_reason")

            with transaction.atomic():
                serializer.save()

                if change_reason:
                    update_change_reason(instance, change_reason)

            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Partially update an activity type.
        """
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)
     
    def destroy(self, request, *args, **kwargs):
        """
        Delete an activity type after checking if it's referenced by active schedules.
        """
        activity_type_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if activity_type is referenced by active Schedule
                if Schedule.objects.filter(activity_type=activity_type_instance).exists():
                    return Response(
                        {'error': 'Cannot delete activity type as it is referenced by active schedules.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete activity type: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class ActivityTypeHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for a activity type.
    """

    permission_classes = [HasActivityTypePermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the activity type change history.
        """

        activity_type_id = request.query_params.get('id')

        if activity_type_id:
            activity_type = get_object_or_404(ActivityType, id=activity_type_id)
            history_records = activity_type.history.all()
        else:
            history_records = ActivityType.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=ActivityTypeSerializer)
        return Response(serializer.data)


class ChecklistTemplateView(DeleteModelMixin, viewsets.ModelViewSet):
    """
    Checklist Template viewset.
    """
    table_config_name = "checklist_template"

    permission_classes = [HasChecklistTemplatePermission]
    serializer_class = ChecklistTemplateSerializer  # Will be imported from schedule app
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["name"]
    ordering_fields = ["name", "created_at", "updated_at", "created_by__username", "item_count"]

    def get_queryset(self):
        return ChecklistTemplate.objects.select_related(
            'created_by',
            'created_by__company',
            'updated_by',
            'updated_by__company',
        ).prefetch_related(
            'items'
        ).annotate(item_count=Count('items')).order_by('-created_at')
    filterset_class = ChecklistTemplateFilter

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        """
        List checklist templates with pagination.
        """
        # placeholder for overriding functionalities

        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """
        Create a new checklist template.
        """
        data = request.data.copy()
        
        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data["company"] = company_id
        data['created_by'] = request.user.id

        serializer = ChecklistTemplateSerializer(
            data=data,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data, 
                status=status.HTTP_201_CREATED, 
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        """
        Update an activity type.
        """
        
        # get company id
        company_id = get_current_company_id()

        # Force the current company context from the token on update
        request.data["company"] = company_id
        request.data['updated_by'] = request.user.id

        # Get the instance
        instance = self.get_object()

        serializer = ChecklistTemplateSerializer(
            instance,
            data=request.data,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Partially update an activity type.
        """

        # get current company id
        company_id = get_current_company_id()

        # Force the current company context from the token on partial update
        request.data["company"] = company_id
        request.data['updated_by'] = request.user.id

        # Get the instance
        instance = self.get_object()

        serializer = ChecklistTemplateSerializer(
            instance,
            data=request.data,
            partial=True,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a checklist template after checking if it's associated with active schedules.
        """
        checklist_template_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if checklist_template is referenced by active Schedule
                if Schedule.objects.filter(checklist_template=checklist_template_instance).exists():
                    return Response(
                        {'error': 'Cannot delete checklist template as it is associated with active schedules.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete checklist template: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserGroupView(DeleteModelMixin, viewsets.ModelViewSet):
    """
    ViewSet for UserGroup model.
    
    This viewset handles CRUD operations for user groups.
    When accessed through the company-specific URL, it filters user groups by company.
    """
    table_config_name = "user_group"
    permission_classes = [HasUserGroupPermission]
    queryset = UserGroup.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).prefetch_related(
        'members'
    ).all().order_by('-created_at')
    serializer_class = UserGroupSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = UserGroupFilter
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'description', 'created_at', 'created_by__username']
    ordering = ['name']    

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        """
        List user groups.
        """
        # placeholder for overriding functionalities

        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """
        Create a user group.
        """
        data = request.data.copy()
        
        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data["company"] = company_id
        data['created_by'] = request.user.id

        serializer = UserGroupSerializer(
            data=data,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data, 
                status=status.HTTP_201_CREATED, 
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        """
        Update a user group.
        """
        # get company id
        company_id = get_current_company_id()

        # Force the current company context from the token on update
        request.data["company"] = company_id
        request.data['updated_by'] = request.user.id

        # Get the instance
        instance = self.get_object()

        serializer = UserGroupSerializer(
            instance,
            data=request.data,
            context={"request": request, "company_id": company_id}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Partially update a user group.
        """

        # get current company id
        company_id = get_current_company_id()

        # Force the current company context from the token on partial update
        request.data["company"] = company_id
        request.data['updated_by'] = request.user.id

        # Get the instance
        instance = self.get_object()

        serializer = UserGroupSerializer(
            instance,
            data=request.data,
            partial=True,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
     
    def destroy(self, request, *args, **kwargs):
        """
        Delete a user group after checking if it's referenced by active schedules.
        """
        user_group_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if user_group is referenced by active Schedule
                if Schedule.objects.filter(user_group=user_group_instance).exists():
                    return Response(
                        {'error': 'Cannot delete user group as it is referenced by active schedules.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete user group: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class CostTemplateView(DeleteModelMixin, viewsets.ModelViewSet):
    """
    ViewSet for CostTemplate model.
    """
    table_config_name = "cost_template"
    queryset = CostTemplate.objects.select_related(
        'created_by',
        'created_by__company',
        'updated_by',
        'updated_by__company',
    ).prefetch_related(
        'items'
    ).all().order_by('-created_at')
    serializer_class = CostTemplateSerializer
    permission_classes = [HasCostTemplatePermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = CostTemplateFilter
    search_fields = ['name', 'created_by__username']
    ordering_fields = ['name', 'created_at', 'created_by__username', 'item_count']
    ordering = ['-created_at']

    def get_queryset(self):
        return super().get_queryset().annotate(item_count=Count('items'))

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        """
        List cost templates
        """

        # Placeholder for listing cost templates
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """
        Create a cost template with its items.
        """
        data = request.data.copy()
        items_data = data.pop('items', [])
        
        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data["company"] = company_id
            
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            # Create the cost template
            cost_template = serializer.save(
                created_by=self.request.user,
                updated_by=self.request.user
            )
            
            # Create the cost template items
            for item_data in items_data:
                CostTemplateItem.objects.create(
                    cost_template=cost_template,
                    label=item_data.get('label', ''),
                    is_mandatory=item_data.get('is_mandatory', False),
                    display_order=item_data.get('display_order', 0)
                )
        
        # Refresh the template to include the items
        cost_template = CostTemplate.objects.get(id=cost_template.id)
        result_serializer = self.get_serializer(cost_template)
        
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """
        Update a cost template with its items.
        """
        instance = self.get_object()
        data = request.data.copy()
        items_data = data.pop('items', [])

        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data["company"] = company_id
        
        serializer = self.get_serializer(instance, data=data, partial=kwargs.get('partial', False))
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            # Update the cost template
            cost_template = serializer.save(updated_by=self.request.user)
            
            # Delete existing items if new items are provided
            if items_data:
                instance.items.all().delete()
                
                # Create new items
                for item_data in items_data:
                    CostTemplateItem.objects.create(
                        cost_template=cost_template,
                        label=item_data.get('label', ''),
                        is_mandatory=item_data.get('is_mandatory', False),
                        display_order=item_data.get('display_order', 0)
                    )
        
        # Refresh the template to include the updated items
        cost_template = CostTemplate.objects.get(id=cost_template.id)
        result_serializer = self.get_serializer(cost_template)
        
        return Response(result_serializer.data)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a cost template after checking if it's associated with active schedules.
        """
        cost_template_instance = self.get_object()

        try:
            with transaction.atomic():
                # Check if cost_template is referenced by active Schedule
                if Schedule.objects.filter(cost_template=cost_template_instance).exists():
                    return Response(
                        {'error': 'Cannot delete cost template as it is associated with active schedules.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete cost template: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class ModelDropdownListView(generics.ListAPIView):
    """
    List all models or create a new one.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ModelSerializer
    queryset = Model.objects.select_related(
        'manufacturer',
        'created_by',
        'updated_by',
    ).all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code", "manufacturer__name", "created_at"]
    filterset_class = ModelFilter
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return ModelMobileDropdownSerializer
        else:
            return ModelWebDropdownSerializer

    def list(self, request, *args, **kwargs):

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
    

class SiteDropdownListView(generics.ListAPIView):
    """
    List all sites.

    When creating a site, the system checks if there's a matching workflow template.
    If a matching template exists, a workflow transaction is created but the site is not created yet.
    The site will be created only after the workflow is approved.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = SiteSerializer
    queryset = Site.objects.select_related(
        'state',
        'state__country',
        'company',
        'created_by',
        'updated_by',       
    ).prefetch_related(
        'locations'
    ).all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = SiteFilter
    search_fields = ["name", "address_line1", "city", "zip_code"]
    ordering_fields = ["name", "city", "zip_code", "country__name", "state__name", "created_at"]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return SiteMobileDropdownSerializer
        else:
            return SiteWebDropdownSerializer

    def list(self, request, *args, **kwargs):

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class LocationDropdownListView(generics.ListAPIView):
    """
    List all locations  .
    
    When creating a location, the system checks if there's a matching workflow template.
    If a matching template exists, a workflow transaction is created but the location is not created yet.
    The location will be created only after the workflow is approved.
    """
    serializer_class = LocationSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    filterset_class = LocationFilter
    search_fields = ["name", "description"]
    ordering_fields = [
        "name", "description", "location_type", "site__name", "parent_location__name",
        "location_hierarchy", "created_at", "level", "lft", "tree_id",
        "child_count", "asset_count"
    ]
    filter_backends = [
        RoleLocationAccessFilterBackend,  # As per RBAC implementation, this is required
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    
    def get_queryset(self):
        qs = Location.objects.select_related(
            'site',
            'parent_location',
            'created_by',
            'updated_by',
        ).filter(is_deleted=False).annotate(
            child_count=Count('child_locations', filter=Q(child_locations__is_deleted=False)),
            asset_count=Count('assets', distinct=True)
        ).order_by('-created_at')

        return qs
    
    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            return LocationMobileDropdownSerializer
        else:
            return LocationWebDropdownSerializer
    
        
    def list(self, request, *args, **kwargs):
        
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset
        
        serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class AssetConditionDropdownListView(generics.ListAPIView):
    """
    GET: List all Asset Conditions.
    """
    queryset = AssetCondition.objects.select_related(
        'created_by',
        'updated_by',
    ).all().order_by('-created_at')
    serializer_class = AssetConditionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = AssetConditionFilter
    search_fields = ["name"]
    ordering_fields = ["name", "description", "created_at"]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return AssetConditionMobileDropdownSerializer
        else:
            return AssetConditionWebDropdownSerializer

    def list(self, request, *args, **kwargs):
        
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
    

class AssetStatusDropdownListView(generics.ListAPIView):
    """
    ViewSet for managing asset statuses.
    Provides CRUD operations for the AssetStatus model.
    """

    queryset = AssetStatus.objects.select_related(
        'created_by',
        'updated_by',
    ).all().order_by('-created_at')
    serializer_class = AssetStatusSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        RoleStatusVisibilityFilterBackend,   # As per RBAC implementation, this is not required
        DjangoFilterBackend,
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "description", "created_at"]
    filterset_class = AssetStatusFilter
    lookup_url_kwarg = "status_id"
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return AssetStatusMobileDropdownSerializer
        else:
            return AssetStatusWebDropdownSerializer
    
    # def list(self, request, *args, **kwargs):
    #     # Apply filters
    #     queryset = self.filter_queryset(self.get_queryset())

    #     page = self.paginate_queryset(queryset)

    #     # Determine which data to serialize (paginated or full queryset)
    #     data_to_serialize = page if page is not None else queryset
        
    #     serializer = self.get_serializer(data_to_serialize, many=True)

    #     if page is not None:
    #         return self.get_paginated_response(serializer.data)
    #     return Response(serializer.data)
    

class ActivityTypeDropdownListView(generics.ListAPIView):
    """
    Activity Type viewset.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ActivityTypeSerializer
    queryset = ActivityType.objects.select_related(
        'created_by',
        'updated_by',
    ).all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    filterset_class = ActivityTypeFilter
    search_fields = ["name", "description"]
    ordering_fields = ["name", "description", "created_at", "updated_at"]
    
    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return ActivityTypeMobileDropdownSerializer
        else:
            return ActivityTypeWebDropdownSerializer
        

class ChecklistTemplateDropdownListView(generics.ListAPIView):
    """
    Checklist Template viewset.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ChecklistTemplateSerializer  # Will be imported from schedule app
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["name"]
    ordering_fields = ["name", "created_at", "updated_at", "created_by__username", "item_count"]

    def get_queryset(self):
        return ChecklistTemplate.objects.select_related(
            'created_by',
            'updated_by',
        ).prefetch_related(
            'items'
        ).annotate(item_count=Count('items')).order_by('-created_at')
    filterset_class = ChecklistTemplateFilter

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return ChecklistTemplateMobileDropdownSerializer
        else:
            return ChecklistTemplateWebDropdownSerializer
        

class UserGroupDropdownListView(generics.ListAPIView):
    """
    ViewSet for UserGroup model.
    
    This viewset handles CRUD operations for user groups.
    When accessed through the company-specific URL, it filters user groups by company.
    """
    permission_classes = [IsAuthenticated]
    queryset = UserGroup.objects.select_related(
        'created_by',
        'updated_by',
    ).prefetch_related(
        'members'
    ).all().order_by('-created_at')
    serializer_class = UserGroupSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = UserGroupFilter
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'description', 'created_at']
    ordering = ['name']


    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return UserGroupMobileDropdownSerializer
        else:
            return UserGroupWebDropdownSerializer
        

class CostTemplateDropdownListView(generics.ListAPIView):
    """
    ViewSet for CostTemplate model.
    """
    queryset = CostTemplate.objects.select_related(
        'created_by',
        'updated_by',
    ).prefetch_related(
        'items'
    ).all().order_by('-created_at')
    serializer_class = CostTemplateSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = CostTemplateFilter
    search_fields = ['name', 'created_by__username']
    ordering_fields = ['name', 'created_at', 'created_by__username', 'item_count']
    ordering = ['-created_at']

    def get_queryset(self):
        return super().get_queryset().annotate(item_count=Count('items'))

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return CostTemplateMobileDropdownSerializer
        else:
            return CostTemplateWebDropdownSerializer


