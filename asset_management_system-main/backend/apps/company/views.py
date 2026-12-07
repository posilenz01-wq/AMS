"""
API views for the assets app.
"""

from rest_framework import generics, status, filters, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from simple_history.utils import update_change_reason
from apps.multi_tenancy import transaction
from apps.company import services
from apps.core.permissions.role_permissions import (
    HasDepartmentPermission,
    IsAdminUser,
    IsSuperAdminUser,
    IsAuthenticated
)

from apps.company.models import Company, Department, AssetIDConfiguration, CompanyProfile
from apps.company.serializers import (
    CompanySerializer,
    AssetIDConfigurationSerializer,
    DepartmentSerializer,
    CompanyProfileSerializer,
    DepartmentMobileDropdownSerializer,
    DepartmentWebDropdownSerializer,
    DepartmentMobileListSerializer
)
from apps.company.filters import DepartmentFilter
from apps.core.serializers.history import ModelHistorySerializer
from apps.core.utils.mixins import DeleteModelMixin
from apps.core.pagination import StandardResultsSetPagination
from apps.workflows.enums import EntityType, EventType
from apps.workflows.services.workflow_template_service import WorkflowTemplateService
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
from apps.workflows.models import WorkflowCondition
from apps.workflows.models_transaction import WorkflowTransaction
from apps.audits.models import AuditAsset
from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferHistory, AssetTransferRequest, AssetTransferRequestDetail
from django.contrib.auth import get_user_model
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)
from apps.core.permissions.role_access import RoleDepartmentAccessFilterBackend


class CompanyListCreateView(generics.ListCreateAPIView):
    """
    List all companies or create a new one.
    """

    permission_classes = [IsAdminUser]
    serializer_class = CompanySerializer
    queryset = Company.objects.all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]
    filterset_fields = ["parent_company", "is_active"]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """
        Optionally filter by parent company.
        """
        queryset = Company.objects.all().order_by('-created_at')
        parent_company_id = self.request.query_params.get("parent_company", None)

        # Filter by parent company (null for top-level companies)
        if parent_company_id == "null":
            queryset = queryset.filter(parent_company__isnull=True)
        elif parent_company_id:
            queryset = queryset.filter(parent_company_id=parent_company_id)

        return queryset


class CompanyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a company.
    """

    permission_classes = [IsSuperAdminUser]
    serializer_class = CompanySerializer
    queryset = Company.objects.all().order_by('-created_at')
    pagination_class = StandardResultsSetPagination


class CompanyHistoryView(generics.RetrieveAPIView):
    """
    Get the change history of a company.
    """
    permission_classes = [IsSuperAdminUser]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the company change history.
        """

        company_id = request.query_params.get('id')

        if company_id:
            company = get_object_or_404(Company, id=company_id)
            history_records = company.history.all().order_by('-history_date')
        else:
            history_records = Company.history.all().order_by('-history_date')

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=CompanySerializer)
        return Response(serializer.data)


class CompanyHierarchyView(APIView):
    """
    Get the company hierarchy.
    """

    permission_classes = [IsSuperAdminUser]
    pagination_class = StandardResultsSetPagination

    def get(self, request):
        """
        Get the company hierarchy.
        """
        # Get query parameters
        root_company_id = request.query_params.get("rootCompanyId")
        include_inactive = (
            request.query_params.get("includeInactive", "false").lower() == "true"
        )

        # Build filter for active/inactive companies
        filters = {}
        if not include_inactive:
            filters["is_active"] = True

        # Get the hierarchy
        if root_company_id:
            # Start from specific company
            root_company = get_object_or_404(Company, id=root_company_id)
            hierarchy = self._build_company_tree(root_company, filters)
            return Response(hierarchy)
        else:
            # Start from top-level companies
            top_companies = Company.objects.filter(
                parent_company__isnull=True, **filters
            )
            hierarchy = [
                self._build_company_tree(company, filters) for company in top_companies
            ]
            return Response(hierarchy)

    def _build_company_tree(self, company, filters):
        """
        Recursively build the company tree.

        Args:
            company: The company to build the tree for.
            filters: Filters to apply to child companies.

        Returns:
            dict: The company tree.
        """
        # Get company details
        result = {
            "id": str(company.id),
            "name": company.name,
            "description": company.description,
            "isActive": company.is_active,
            "children": [],
        }

        # Get child companies
        children = company.child_companies.filter(**filters)

        # Add children recursively
        for child in children:
            result["children"].append(self._build_company_tree(child, filters))

        return result


class CompanyProfileView(ModelViewSet):
    """
    Retrieve or update a company profile, including logo upload.
    """
    queryset = CompanyProfile.objects.all()
    serializer_class = CompanyProfileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, company_id=None):
        """
        Retrieve the company profile.
        """
        if company_id:
            profile = CompanyProfile.objects.filter(company_id=company_id).first()
            if profile:
                return Response(self.get_serializer(profile).data)
            return Response({"detail": "Profile not found."}, status=status.HTTP_404_NOT_FOUND)

    def partial_update(self, request, company_id=None):
        """
        Update the company profile, including logo upload.
        """
        if company_id:
            profile = CompanyProfile.objects.filter(company_id=company_id).first()
            if not profile:
                required_data = {
                    "company_id": company_id
                }
                profile, _ = CompanyProfile.objects.get_or_create(**required_data)

            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()

            return Response(serializer.data)

        return Response({"detail": "Company ID is required."}, status=status.HTTP_400_BAD_REQUEST)

class DepartmentListCreateView(generics.ListCreateAPIView):
    """
    List all departments or create a new one.
    """

    table_config_name = "department"
    permission_classes = [HasDepartmentPermission]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.select_related(
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = DepartmentFilter
    ordering_fields = ["name", "department_code", "description", "created_at"]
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
        Create a new department or trigger a workflow if a matching template exists.
        """
        # Get the serializer with the request data
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Convert validated_data to a JSON-serializable format
        department_data = serializer.validated_data.copy()

        # Replace company object with its ID
        if 'company' in department_data and department_data['company']:
            department_data['company'] = str(department_data['company'].id)


        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='department',
            event_type=EventType.CREATE,
            user=request.user,
            form_data=department_data
        )

        if matching_template:
            # Trigger workflow instead of creating department
            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to create a department with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_department_workflow(
                event_type=EventType.CREATE,
                department_data=department_data,
                user=request.user,
                ref_obj_class=Department
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Proceed with normal department creation
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def list(self, request, *args, **kwargs):
        """
        List departments with optional filtering by company.
        """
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
                serializer = DepartmentMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = DepartmentMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
                serializer = DepartmentWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
    
class DepartmentDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a department.
    """

    permission_classes = [HasDepartmentPermission]
    serializer_class = DepartmentSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    queryset = Department.objects.select_related(
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filterset_class = DepartmentFilter
    pagination_class = StandardResultsSetPagination


    def update(self, request, *args, **kwargs):
        """
        Update an existing department or trigger a workflow if a matching template exists.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        # Get the serializer with the request data
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        department_id = self.kwargs.get("pk")

        # Convert validated_data to a JSON-serializable format
        department_data = serializer.validated_data.copy()

        # Replace company object with its ID
        if 'company' in department_data and department_data['company']:
            department_data['company'] = str(department_data['company'].id)


        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        department_data['change_reason'] = change_reason

        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type='department',
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=department_data
        )

        if matching_template:
            # Trigger workflow instead of creating department
            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update an existing department with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_department_workflow(
                event_type='update',
                department_data=department_data,
                user=request.user,
                reference_object= instance,
                ref_obj_class=Department
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Proceed with normal department updation
            with transaction.atomic():
                self.perform_update(serializer)

                if change_reason:
                    update_change_reason(instance, change_reason)

                return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        """
        Delete department after removing all references.
        Prevent deletion if referenced by WorkflowCondition, WorkflowTransaction, or AuditAsset.
        """
        department = self.get_object()

        # Check for workflow-related references that prevent deletion
        # Check WorkflowCondition references
        if WorkflowCondition.is_referenced(department.id, field_name_icontains='department'):
            return Response(
                {"detail": "Cannot delete department. It is referenced by workflow conditions."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check WorkflowTransaction references
        workflow_transactions = WorkflowTransaction.objects.filter(
            form_data__icontains=str(department.id)
        )
        if workflow_transactions.exists():
            return Response(
                {"detail": "Cannot delete department. It is referenced by workflow transactions."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if department assets are referenced by AuditAsset
        audit_assets = AuditAsset.objects.filter(
            asset__department=department
        )
        if audit_assets.exists():
            return Response(
                {"detail": "Cannot delete department. Assets in this department are referenced by audit assets."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Block deletion if any assets are currently assigned to this department
        if Asset.objects.filter(department=department).exists():
            return Response(
                {"detail": "Cannot delete department. There are assets assigned to this department."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Remove all department references before deletion
        User = get_user_model()

        # Set department to NULL in related models
        Asset.objects.filter(department=department).update(department=None)
        AssetTransferHistory.objects.filter(department=department).update(department=None)
        AssetTransferRequest.objects.filter(target_department=department).update(target_department=None)
        AssetTransferRequestDetail.objects.filter(current_department=department).update(current_department=None)

        # Proceed with deletion
        return super().destroy(request, *args, **kwargs)

    '''
    def perform_update(self, serializer):
        """
        Track changes when updating a department.
        """
        # Get the current department
        department = self.get_object()

        # Get the change reason from request data
        change_reason = self.request.data.get("changeReason")

        # Save the updated department
        updated_department = serializer.save()

        # Track changes
        for field_name, new_value in serializer.validated_data.items():
            old_value = getattr(department, field_name)

            # Skip if the value hasn't changed
            if old_value == new_value:
                continue

            # Handle foreign keys
            if field_name in ["company", "contact_person"]:
                if old_value:
                    old_value_str = str(old_value.id)
                else:
                    old_value_str = None

                if new_value:
                    new_value_str = str(new_value.id)
                else:
                    new_value_str = None
            else:
                old_value_str = str(old_value) if old_value is not None else None
                new_value_str = str(new_value) if new_value is not None else None

            # Create history record
            DepartmentChangeHistory.objects.create(
                department=updated_department,
                field_name=field_name,
                old_value=old_value_str,
                new_value=new_value_str,
                changed_by=self.request.user,
                change_reason=change_reason,
            )

    '''

class DepartmentHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for all departments or specific department by ID.
    """

    permission_classes = [HasDepartmentPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the change history for all departments or specific department by ID.
        """

        department_id = request.query_params.get('id')

        if department_id:
            department = get_object_or_404(Department, id=department_id)
            history_records = department.history.all().order_by('-history_date')
        else:
            history_records = Department.history.all().order_by('-history_date')

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=DepartmentSerializer)
        return Response(serializer.data)


class AssetIDConfigurationListCreateView(generics.ListCreateAPIView):
    """
    List all asset id configuration or create a new one.
    """

    permission_classes = [IsAdminUser]
    serializer_class = AssetIDConfigurationSerializer
    queryset = AssetIDConfiguration.objects.all().order_by('-created_at')
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["company"]
    ordering_fields = ["company", "created_at"]
    filterset_fields = ["is_active"]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """
        Optionally filter by company.
        """
        queryset = AssetIDConfiguration.objects.all().order_by('-created_at')
        company_id = self.request.query_params.get("company", None)
        if company_id:
            queryset = queryset.filter(company_id=company_id)
        return queryset

    def post(self, request):
        """
        Create a new asset id configuration.
        """

        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            asset_id_config = services.create_asset_id_config(data=serializer.validated_data)

            headers = self.get_success_headers(serializer.data)
            return Response(
                {
                    "asset_id_configuration": AssetIDConfigurationSerializer(asset_id_config).data,
                    "message": "Asset id configuration created successfully"
                },
                status=status.HTTP_201_CREATED,
                headers=headers,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AssetIDConfigurationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete an asset id configuration.
    """

    permission_classes = [IsAdminUser]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    serializer_class = AssetIDConfigurationSerializer
    queryset = AssetIDConfiguration.objects.all().order_by('-created_at')
    pagination_class = StandardResultsSetPagination





# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class DepartmentDropdownListView(generics.ListAPIView):
    """
    List all departments for dropdowns.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.select_related(
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        RoleDepartmentAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = DepartmentFilter
    ordering_fields = ["name", "department_code", "description", "created_at"]
    pagination_class = StandardResultsSetPagination
    search_fields = ["name"]

    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return DepartmentMobileDropdownSerializer
        else:
            return DepartmentWebDropdownSerializer
