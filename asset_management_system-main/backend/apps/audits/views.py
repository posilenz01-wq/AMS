from rest_framework import viewsets, permissions, status, filters
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Count, Q
from django.db import transaction
import logging

from apps.audits.models import (
    AuditRequest, DetailedAuditConfig, SpecificAssetAuditConfig, AuditAsset,
    AuditStatusHistory, AuditStatus, AuditAssetStatus, AuditType, AuditScope, AuditScanType
)
from apps.audits.services import AuditStatusService, AssetFilterService
from apps.custom_forms.utils import wrap_mobile_schema_response
from apps.audits.rfid import RFIDScanService
from apps.audits.summary import AuditSummaryService
from apps.audits.serializers import (
    AuditRequestSerializer, DetailedAuditConfigSerializer,
    SpecificAssetAuditConfigSerializer, AuditAssetSerializer,
    AuditRequestMobileSerializer, AuditAssetMobileSerializer,
    AuditStatusHistorySerializer
)
from apps.core.permissions.role_permissions import HasAuditPermission, IsAuditorOrAssetManager, CanAccessAuditSummary, HasAuditTaskExecutePermission, HasUserPermission
from apps.core.filters import IsActiveFilterBackend, HasAppAccessFilterBackend
from apps.core.pagination import StandardResultsSetPagination
from apps.users.filters import UserFilter
from apps.users.models import User, RolePermission
from apps.users.serializers import UserDropDownSerializer
from apps.assets.models import Asset
from apps.core.utils.location import check_location_range
from apps.core.enums import PermissionAction, PermissionEntityType
from apps.audits.filters import AuditAssetFilter, AuditRequestFilter

# Runtime filter backends for cf=true support
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)

logger = logging.getLogger(__name__)


def _get_nearest_location_id(latitude: float, longitude: float) -> 'uuid.UUID | None':
    """
    Return the ID of the nearest active Location within 100 metres of the given
    coordinates, or None if no such location exists.
    """
    from apps.master.models import Location
    from math import radians, cos, sin, asin, sqrt

    def _haversine(lat1, lon1, lat2, lon2):
        R = 6371
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        return 2 * R * asin(sqrt(a))

    MAX_NEARBY_KM = 0.1  # 100 metres
    nearest_id = None
    min_dist = float('inf')
    for loc in Location.objects.filter(
        latitude__isnull=False, longitude__isnull=False,
        is_deleted=False
    ).values('id', 'latitude', 'longitude'):
        d = _haversine(latitude, longitude, float(loc['latitude']), float(loc['longitude']))
        if d < min_dist and d <= MAX_NEARBY_KM:
            min_dist = d
            nearest_id = loc['id']
    return nearest_id

class AuditRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing audit requests.
    
    Provides CRUD operations for audit requests.
    """
    queryset = AuditRequest.objects.select_related(
        'created_by',
        'assigned_auditor',
        're_verifier'
    ).all().annotate(
        total_assets_count=Count('audit_assets'),
        verified_assets_count=Count('audit_assets', filter=~Q(audit_assets__status=AuditAssetStatus.NO_ACTION)),
        pending_assets_count=Count('audit_assets', filter=Q(audit_assets__status=AuditAssetStatus.NO_ACTION)),
        extra_assets_count=Count('audit_assets', filter=Q(audit_assets__is_extra_asset=True))
    ).order_by('-created_at')
    serializer_class = AuditRequestSerializer
    permission_classes = [HasAuditPermission, IsAuditorOrAssetManager]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = AuditRequestFilter
    ordering_fields = ['name', 'start_date', 'end_date', 'created_at', 'updated_at']
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination
    
    # table_config_name links this view to the "audit_request" TableConfig in the
    # registry, enabling the cf=true runtime filter/ordering path.
    table_config_name = "audit_request"

    def get_runtime_filter_backends(self):
        """
        Switch filter backends based on the ?cf=true query parameter.

        cf=true  — use RuntimeDjangoFilterBackend + RuntimeOrderingBackend.
                   Filter params follow the {filter_key}__{operator} convention
                   from the table_config registry. Custom fields are supported.
        cf=false — use legacy DjangoFilterBackend + OrderingFilter.
                   Filter params follow the FilterSet field names.
        """
        if self.request.query_params.get("cf") == "true":
            logger.info("Using runtime filter backends for AuditRequestViewSet (cf=true)")
            return [
                RuntimeDjangoFilterBackend,
                RuntimeOrderingBackend,
                CustomFieldFilterBackend,
                CustomFieldOrderingBackend,
            ]
        else:
            logger.info("Using legacy filter backends for AuditRequestViewSet (cf=false)")
            return [DjangoFilterBackend, OrderingFilter]

    def filter_queryset(self, queryset):
        """
        Apply either the legacy or runtime table-config filter backend chain.

        DRF reads ``self.filter_backends`` directly; it does not call a
        ``get_filter_backends()`` hook here. This keeps ``?cf=true`` wired to
        the custom-field filter and ordering backends before pagination.
        """
        for backend in list(self.get_runtime_filter_backends()):
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def _get_matching_assets_count(self, request_data):
        """
        Get count of matching assets based on filter criteria from request data.

        Args:
            request_data: The request data containing filter criteria

        Returns:
            int: Count of matching assets
        """
        # Convert request_data dict to DetailedAuditConfig-like object
        class DetailedAuditConfigDict:
            def __init__(self, data):
                self.categories = data.get('categories', [])
                self.locations = data.get('locations', [])
                self.departments = data.get('departments', [])
                self.statuses = data.get('statuses', [])
                self.conditions = data.get('conditions', [])

        config_obj = DetailedAuditConfigDict(request_data)

        # Use AssetFilterService to apply filters and get matching asset IDs
        matching_asset_ids = AssetFilterService.apply_filters(config_obj)
        return len(matching_asset_ids)

    def _create_specific_audit_config(self, audit_request, validated_data):
        """
        Create specific asset audit configuration.
        """
        asset_ids = validated_data.get('assets', [])
        config = SpecificAssetAuditConfig.objects.create(audit_request=audit_request)
        AuditAsset.objects.bulk_create([
            AuditAsset(
                audit_request=audit_request,
                specific_config=config,
                asset_id=asset_id,
                status=AuditAssetStatus.NO_ACTION,
            )
            for asset_id in asset_ids
        ])
        return config

    def _create_detailed_audit_config(self, audit_request, validated_data):
        """
        Create detailed audit configuration.
        """
        config = DetailedAuditConfig.objects.create(
            audit_request=audit_request,
            categories=validated_data.get('categories', []),
            locations=validated_data.get('locations', []),
            departments=validated_data.get('departments', []),
            statuses=validated_data.get('statuses', []),
            conditions=validated_data.get('conditions', []),
        )
        AssetFilterService.create_audit_assets(audit_request)
        return config

    def create(self, request, *args, **kwargs):
        """
        Create an audit request with appropriate configuration based on audit scope.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                # Determine audit scope from validated data and validate it explicitly
                audit_scope = serializer.validated_data.get('audit_scope')
                if audit_scope not in (AuditScope.SPECIFIC, AuditScope.DETAILED):
                    raise ValidationError(_("Invalid or unsupported audit_scope value."))

                if audit_scope == AuditScope.SPECIFIC:
                    # Validate asset_ids for specific audit scope
                    asset_ids = request.data.get('assets', [])
                    if not asset_ids:
                        raise ValidationError(_("At least one asset must be provided for specific audit configuration."))

                    # Validate that all asset_ids exist
                    existing_assets = Asset.objects.filter(id__in=asset_ids).values_list('id', flat=True)
                    missing_assets = set(asset_ids) - set(str(asset_id) for asset_id in existing_assets)
                    if missing_assets:
                        raise ValidationError(_(f"Assets with IDs {list(missing_assets)} do not exist."))
                elif audit_scope == AuditScope.DETAILED:
                    # Validate that matching assets were found for detailed audit scope
                    matching_assets_count = self._get_matching_assets_count(request.data)
                    if matching_assets_count == 0:
                        raise ValidationError(_("No matching assets found for the specified detailed audit configuration."))

                # Create the audit request
                audit_request = serializer.save()

                # Create appropriate configuration based on audit_scope
                if audit_scope == AuditScope.SPECIFIC:
                    self._create_specific_audit_config(audit_request, request.data)
                elif audit_scope == AuditScope.DETAILED:
                    self._create_detailed_audit_config(audit_request, request.data)

                headers = self.get_success_headers(serializer.data)
                return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

        except ValueError as e:
            raise
        except Exception as e:
            raise ValidationError(_(f"Failed to create audit: {str(e)}"))

    def update(self, request, *args, **kwargs):
        """
        Update an audit request and handle changes to audit scope and configuration.
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # Check if the audit request is in a state where it can be updated
        if instance.status not in [AuditStatus.PENDING]:
            raise ValidationError(_("Cannot update an audit that is not in PENDING state."))

        try:
            with transaction.atomic():
                # Handle audit scope changes
                audit_scope = serializer.validated_data.get('audit_scope')

                # Validate audit scope
                if audit_scope not in (AuditScope.SPECIFIC, AuditScope.DETAILED):
                    raise ValidationError(_("Invalid or unsupported audit_scope value."))

                if audit_scope == AuditScope.SPECIFIC:
                    # Validate asset_ids for specific audit scope
                    asset_ids = request.data.get('assets', [])
                    if not asset_ids:
                        raise ValidationError(_("At least one asset must be provided for specific audit configuration."))

                    # Validate that all asset_ids exist
                    existing_assets = Asset.objects.filter(id__in=asset_ids).values_list('id', flat=True)
                    missing_assets = set(asset_ids) - set(str(asset_id) for asset_id in existing_assets)
                    if missing_assets:
                        raise ValidationError(_(f"Assets with IDs {list(missing_assets)} do not exist."))
                elif audit_scope == AuditScope.DETAILED:
                    # Validate that matching assets were found for detailed audit scope
                    matching_assets_count = self._get_matching_assets_count(request.data)
                    if matching_assets_count == 0:
                        raise ValidationError(_("No matching assets found for the specified detailed audit configuration."))

                # Delete existing configuration
                if instance.audit_scope == AuditScope.SPECIFIC and hasattr(instance, 'specific_config'):
                    instance.specific_config.delete()
                elif instance.audit_scope == AuditScope.DETAILED and hasattr(instance, 'detailed_config'):
                    instance.detailed_config.delete()

                # Create new configuration based on new audit_scope
                if audit_scope == AuditScope.SPECIFIC:
                    self._create_specific_audit_config(instance, request.data)
                elif audit_scope == AuditScope.DETAILED:
                    self._create_detailed_audit_config(instance, request.data)

                self.perform_update(serializer)
                return Response(serializer.data)

        except ValidationError as e:
            raise
        except Exception as e:
            raise ValidationError(f"Failed to update audit: {str(e)}")
    
    def get_object(self):
        """
        Override to handle special cases for certain actions.
        """
        obj = super().get_object()
        
        # For the summary action, bypass additional permission checks
        if self.action == 'summary':
            return obj
            
        return obj

    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        """
        queryset = super().get_queryset()
        
        # If accessing the summary endpoint, return all audit requests
        if self.action == 'summary':
            return queryset

        # Optimize queries by prefetching config relations only for retrieve action
        if self.action == 'retrieve':
            queryset = queryset.prefetch_related(
                'specific_config',
                'detailed_config'
            )
        
        # If the user is a superuser, return all audit requests
        if self.request.user.is_superuser:
            return queryset
            
        """
        # If the user is an auditor, return audit requests assigned to them
        # Check if user has auditor role by name to avoid UUID conversion issues
        is_auditor = False
        if hasattr(self.request.user, 'role_assignments'):
            is_auditor = self.request.user.role_assignments.filter(role__name='auditor').exists()
            
        if is_auditor:
            return queryset.filter(
                Q(assigned_auditor=self.request.user) |
                Q(re_verifier=self.request.user) |
                Q(created_by=self.request.user)
            )
            
        # If the user is an asset manager, return all audit requests
        # Check if user has asset_manager role by name to avoid UUID conversion issues
        is_asset_manager = False
        if hasattr(self.request.user, 'role_assignments'):
            is_asset_manager = self.request.user.role_assignments.filter(role__name='asset_manager').exists()
            
        if is_asset_manager:
            return queryset
            
        """
        # For users without specific roles, return audits where they are re_verifier or created by them
        return queryset.filter(
            Q(assigned_auditor=self.request.user) |
            Q(re_verifier=self.request.user) |
            Q(created_by=self.request.user)
        )

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve audit request with config data based on audit scope.
        For mobile clients the response is wrapped as {data, schema}.
        """
        instance = self.get_object()
        client = request.headers.get('requesting-client', None)

        if client == 'mobile':
            serializer = AuditRequestMobileSerializer(instance, context=self.get_serializer_context())
        else:
            serializer = self.get_serializer(instance)

        data = serializer.data

        # Append config data based on audit scope
        if instance.audit_scope == AuditScope.SPECIFIC:
            if hasattr(instance, 'specific_config') and instance.specific_config is not None:
                data['config'] = SpecificAssetAuditConfigSerializer(instance.specific_config).data
            else:
                data['config'] = None
        elif instance.audit_scope == AuditScope.DETAILED:
            if hasattr(instance, 'detailed_config') and instance.detailed_config is not None:
                data['config'] = DetailedAuditConfigSerializer(instance.detailed_config).data
            else:
                data['config'] = None

        if client == 'mobile':
            return Response(wrap_mobile_schema_response(data, AuditRequest))

        return Response(data)

    def list(self, request, *args, **kwargs):
        """
        List audit requests with custom filtering and serialization based on client type.
        """
        client = request.headers.get('requesting-client', None)

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # This is needed to support the "Pending Re-verification" tab, which shows audits that are pending re-verification and assigned to the current user.
        if request.query_params.get('statuses') == 'pending_reverifier':
            queryset = queryset.filter(
                status=AuditStatus.PENDING_REVERIFIER,
                re_verifier=request.user
            )

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        # Choose serializer based on client and view
        if client == 'mobile':
            serializer = AuditRequestMobileSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        # Return paginated or unpaginated response
        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(serializer.data)

        
    @action(detail=True, methods=['post'], permission_classes=[HasAuditTaskExecutePermission])
    def add_extra_asset(self, request, pk=None):
        """
        Add an extra asset to an audit request.

        This endpoint allows adding assets that weren't originally part of the audit configuration.
        """
        raise ValidationError(
            "This api is depreciated. if need to add/edit assets in audits then proceed with edit audit request"
        )

        # audit_request = self.get_object()

        # # Check if the audit request is in a state where assets can be added
        # if audit_request.status not in [AuditStatus.PENDING, AuditStatus.IN_PROGRESS]:
        #     return Response(
        #         {"detail": "Cannot add assets to an audit that is not in PENDING or IN_PROGRESS state."},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        # # Validate that asset_id is provided
        # asset_id = request.data.get('asset_id')
        # if not asset_id:
        #     return Response(
        #         {"detail": "asset_id is required."},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        # # Check if the asset is already part of the audit
        # if AuditAsset.objects.filter(audit_request=audit_request, asset_id=asset_id).exists():
        #     return Response(
        #         {"detail": "This asset is already part of the audit."},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        # # Create a new AuditAsset entry
        # audit_asset = AuditAsset.objects.create(
        #     audit_request=audit_request,
        #     specific_config=getattr(audit_request, 'specific_config', None),
        #     asset_id=asset_id,
        #     status=AuditAssetStatus.NO_ACTION,
        #     is_extra_asset=True,
        #     remarks=request.data.get('remarks', '')
        # )

        # serializer = AuditAssetSerializer(audit_asset)
        # return Response(serializer.data, status=status.HTTP_201_CREATED)
        
    @action(detail=False, methods=['get'], permission_classes=[HasAuditTaskExecutePermission])
    def pending_audits(self, request):
        """
        Retrieve pending audits for the current user.
        
        This endpoint returns audits that are pending for the current user based on their role.
        """
        queryset = super().get_queryset()
        user = request.user
        
        # For auditors, return audits assigned to them that are in PENDING or IN_PROGRESS state
        # Check if user has auditor role by name to avoid UUID conversion issues
        is_auditor = False
        if hasattr(user, 'role_assignments'):
            is_auditor = user.role_assignments.filter(role__name='auditor').exists()
            
        if is_auditor or (hasattr(user, 'is_superuser') and user.is_superuser):
            # Get audits where user is the assigned auditor
            auditor_audits = queryset.filter(
                assigned_auditor=user,
                status__in=[AuditStatus.PENDING, AuditStatus.IN_PROGRESS]
            )
            
            # Get audits where user is the re-verifier
            reverifier_audits = queryset.filter(
                re_verifier=user,
                status=AuditStatus.PENDING_REVERIFIER
            )
            
            # Combine the querysets
            queryset = auditor_audits | reverifier_audits
        
        # For re-verifiers, return audits assigned to them for re-verification
        # Check if the user is assigned as a re-verifier for any audit
        elif user.id:
            # Get audits where user is the re-verifier and status is PENDING_REVERIFIER
            queryset = queryset.filter(
                re_verifier=user,
                status=AuditStatus.PENDING_REVERIFIER
            )
        
        # For asset managers, return all pending audits
        # Check if user has asset_manager role by name to avoid UUID conversion issues
        elif hasattr(user, 'role_assignments') and user.role_assignments.filter(role__name='asset_manager').exists():
            queryset = queryset.filter(
                status__in=[AuditStatus.PENDING, AuditStatus.IN_PROGRESS, AuditStatus.PENDING_REVERIFIER]
            )
        
        # For other users, return audits created by them that are not completed
        else:
            queryset = queryset.filter(
                created_by=user,
                status__in=[AuditStatus.PENDING, AuditStatus.IN_PROGRESS, AuditStatus.PENDING_REVERIFIER]
            )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
        
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated, CanAccessAuditSummary])
    def summary(self, request, pk=None):
        """
        Retrieve a summary of the audit request.
        
        This endpoint provides a summary of the audit status, including counts of assets by status.
        """
        audit_request = self.get_object()
        
        # Use the AuditSummaryService to generate the summary
        summary = AuditSummaryService.generate_summary(audit_request)
        
        # Get the latest status history entry for additional context
        latest_status_history = AuditStatusHistory.objects.filter(
            audit_request=audit_request
        ).order_by('-changed_at').first()
        
        # Add the latest status change to the summary
        if latest_status_history:
            summary['latest_status_change'] = {
                'status': latest_status_history.status,
                'changed_at': latest_status_history.changed_at,
                'changed_by': latest_status_history.changed_by.get_full_name() if latest_status_history.changed_by else None,
                'comments': latest_status_history.comments
            }
        
        return Response(summary)
        
    @action(detail=True, methods=['get'])
    def export_summary(self, request, pk=None):
        """
        Export a summary report for the audit request.
        
        This endpoint generates and exports a summary report in the specified format.
        """
        audit_request = self.get_object()
        
        # Get the requested format (default to JSON)
        format = request.query_params.get('format', 'json').lower()
        
        # Use the AuditSummaryService to export the summary
        try:
            exported_summary = AuditSummaryService.export_summary(audit_request, format)
            
            # Set the appropriate content type and filename
            if format == 'json':
                content_type = 'application/json'
                filename = f"audit_summary_{audit_request.id}.json"
            elif format == 'csv':
                content_type = 'text/csv'
                filename = f"audit_summary_{audit_request.id}.csv"
            elif format == 'pdf':
                content_type = 'application/pdf'
                filename = f"audit_summary_{audit_request.id}.pdf"
            else:
                return Response(
                    {"detail": f"Unsupported format: {format}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create the response with the appropriate headers
            response = Response(exported_summary, content_type=content_type)
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            return Response(
                {"detail": f"Error exporting summary: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    @action(detail=True, methods=['get'], url_path='download_report',
            permission_classes=[permissions.IsAuthenticated, CanAccessAuditSummary])
    def download_report(self, request, pk=None):
        """
        Trigger async generation of the two-sheet Excel audit report.

        Returns HTTP 202 immediately. The Celery task uploads the file to cloud
        storage and sends a REPORT_DOWNLOAD notification with the download link.
        """
        from apps.audits.tasks import audit_report_export_task

        audit_request = self.get_object()
        audit_report_export_task.delay(
            audit_request_id=str(audit_request.id),
            user_id=str(request.user.id),
            company_id=str(audit_request.company.id),
        )
        return Response(
            {
                "message": "Report generation started. You will be notified when it is ready for download.",
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=['post'])
    def process_rfid_scan(self, request, pk=None):
        """
        Process RFID scan data for the audit request.
        
        This endpoint processes RFID scan data to verify assets.
        """
        audit_request = self.get_object()
        
        # Get the scanned RFID tags from the request
        scanned_rfid_tags = request.data.get('rfid_tags', [])
        
        if not scanned_rfid_tags:
            return Response(
                {"detail": "No RFID tags provided."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Use the RFIDScanService to process the scan data
        result = RFIDScanService.process_scan_data(audit_request.id, scanned_rfid_tags, request.user)
        
        if not result.get('success', False):
            return Response(
                {"detail": result.get('error', 'Error processing RFID scan data.')},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response(result)
        
    @action(detail=True, methods=['post'], permission_classes=[HasAuditTaskExecutePermission])
    def approve(self, request, pk=None):
        """
        Approve an audit after reverification.
        
        This endpoint allows a re-verifier to approve an audit, marking it as completed.
        """
        audit_request = self.get_object()
        
        # Check if the user is the assigned re-verifier
        if request.user != audit_request.re_verifier:
            return Response(
                {"detail": "Only the assigned re-verifier can approve this audit."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if the audit request is in the correct state
        if audit_request.status != AuditStatus.PENDING_REVERIFIER:
            return Response(
                {"detail": "This audit is not in the PENDING_REVERIFIER state."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get comments from the request
        comments = request.data.get('comments', '')
        
        # Use the AuditStatusService to approve the audit
        success = AuditStatusService.approve_audit(audit_request, request.user, comments)
        
        if not success:
            return Response(
                {"detail": "Failed to approve the audit."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(audit_request)
        return Response(serializer.data)
        
    @action(detail=True, methods=['post'], permission_classes=[HasAuditTaskExecutePermission])
    def decline(self, request, pk=None):
        """
        Decline an audit after reverification.
        
        This endpoint allows a re-verifier to decline an audit, resetting it to pending status
        and requiring a revised end date.
        """
        audit_request = self.get_object()
        
        # Check if the user is the assigned re-verifier
        if request.user != audit_request.re_verifier:
            return Response(
                {"detail": "Only the assigned re-verifier can decline this audit."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if the audit request is in the correct state
        if audit_request.status != AuditStatus.PENDING_REVERIFIER:
            return Response(
                {"detail": "This audit is not in the PENDING_REVERIFIER state."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate that revised_end_date is provided
        revised_end_date = request.data.get('revised_end_date')
        if not revised_end_date:
            return Response(
                {"detail": "revised_end_date is required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get comments from the request
        comments = request.data.get('comments', '')
        
        # Use the AuditStatusService to decline the audit
        success = AuditStatusService.decline_audit(
            audit_request,
            request.user,
            revised_end_date,
            comments
        )
        
        if not success:
            return Response(
                {"detail": "Failed to decline the audit."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(audit_request)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[HasAuditTaskExecutePermission])
    def validate_assets(self, request, pk=None):
        """
        Validate a batch of scanned asset tags against the audit, applying location-aware
        classification.  Supports both barcode (asset_tag field) and RFID (rfid_epc_id field).

        ── Classification rules ────────────────────────────────────────────────────────────
        PRESENT  : Tag resolves to an asset that is in audit scope AND the scan coordinates
                   are within 100 m of the asset's registered location (or the asset has no
                   location on record — location check is skipped).
        EXTRA    : Tag resolves to a known AMS asset, but either:
                     a) the asset is NOT in the audit scope (out-of-scope), OR
                     b) the asset IS in scope but was scanned from the wrong location.
                   In both cases the scanned coordinates + nearest Location FK are stored so
                   the discrepancy can be reviewed.
        INVALID  : Tag does not match any asset in AMS at all (completely unknown tag).
                   A new AuditAsset row is created with asset=NULL, storing the raw
                   scanned_tag string and the scan coordinates.

        ── Idempotency ─────────────────────────────────────────────────────────────────────
        This endpoint is safe to call multiple times for the same tags.  Re-scanning an
        EXTRA asset from the correct location will promote it to PRESENT.  Re-scanning an
        out-of-scope EXTRA asset keeps it EXTRA.  Re-scanning an INVALID tag updates its
        stored coordinates.

        ── Request body ────────────────────────────────────────────────────────────────────
        {
            "asset_tags": ["TAG001", "TAG002"],   // list of scanned tag strings
            "latitude": 12.9716,                  // scan location (required)
            "longitude": 77.5946,
            "scan_type": "barcode"                // "barcode" (default) or "rfid"
        }

        ── Response ────────────────────────────────────────────────────────────────────────
        {
            "detail": "Assets validated successfully",
            "scan_type": "barcode",
            "present_count": <int>,
            "extra_count": <int>,
            "invalid_count": <int>
        }
        """
        # ── Step 1: Parse and validate the incoming request ──────────────────────────────
        audit_request = self.get_object()
        asset_tags = request.data.get('asset_tags', [])
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        scan_type = request.data.get('scan_type', 'barcode').lower()  # 'barcode' or 'rfid'

        if scan_type not in ('barcode', 'rfid'):
            return Response({'detail': "scan_type must be either 'barcode' or 'rfid'"}, status=status.HTTP_400_BAD_REQUEST)

        if not asset_tags or latitude is None or longitude is None:
            return Response({'detail': 'asset_tags, latitude and longitude are required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            latitude, longitude = float(latitude), float(longitude)
        except (ValueError, TypeError):
            return Response({'detail': 'latitude and longitude must be valid numbers'}, status=status.HTTP_400_BAD_REQUEST)

        # ── Step 2: Authorisation — only the assigned auditor/creator may scan ───────────
        user = request.user
        if ((audit_request.audit_type == AuditType.AIDED and audit_request.assigned_auditor != user) or
                (audit_request.audit_type == AuditType.SELF and audit_request.created_by != user)):
            return Response({'detail': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

        # ── Step 3: Look up scanned tags in the Asset table ──────────────────────────────
        # The lookup field differs by scan type: barcode scans match asset_tag,
        # RFID scans match rfid_epc_id.
        # We fetch the asset's registered location coordinates at the same time to avoid
        # a second query during classification.
        lookup_field = 'rfid_epc_id' if scan_type == 'rfid' else 'asset_tag'
        assets_qs = Asset.objects.filter(**{f'{lookup_field}__in': asset_tags})
        asset_rows = list(assets_qs.values_list('id', lookup_field, 'location__latitude', 'location__longitude'))

        # Tags that matched an Asset row vs. tags that had no match at all
        found_tags = {row[1] for row in asset_rows}
        missing_tags = list(set(asset_tags) - found_tags)  # → INVALID candidates

        # ── Step 4: Build the set of asset IDs that belong to this audit ─────────────────
        # "In scope" = originally added when the audit was created (is_extra_asset=False).
        # We exclude null-asset rows (INVALID records that have no linked Asset) to keep
        # the set clean and avoid spurious membership checks later.
        # NOTE: is_extra_asset is a transitional field kept until status-based logic fully
        # replaces it.  Out-of-scope EXTRA rows created by this API set is_extra_asset=True
        # so they are never mistakenly treated as in-scope on subsequent scans.
        in_scope_audit_asset_ids = set(
            AuditAsset.objects.filter(
                audit_request=audit_request,
                is_extra_asset=False,
                asset__isnull=False,
            ).values_list('asset_id', flat=True)
        )

        # ── Step 5: Classify each found asset as PRESENT or EXTRA ────────────────────────
        now = timezone.now()
        present_ids, extra_ids = set(), set()

        for asset_id, _tag, asset_lat, asset_lng in asset_rows:
            in_scope = asset_id in in_scope_audit_asset_ids

            if not in_scope:
                # Asset exists in AMS but was not included when the audit was set up.
                # It is an out-of-scope find → EXTRA.
                extra_ids.add(asset_id)
                continue

            # Asset is in scope — check whether the scan happened at the right place.
            # If the asset has no registered location, we skip the check (location_ok=True).
            if asset_lat and asset_lng:
                location_ok = check_location_range(latitude, longitude, float(asset_lat), float(asset_lng), 0.1)
            else:
                location_ok = True

            if location_ok:
                # Correct asset, correct location → PRESENT
                present_ids.add(asset_id)
            else:
                # Correct asset, wrong location → EXTRA (misplaced).
                # is_extra_asset intentionally stays False here so that if the same
                # asset is later scanned from the right place it can recover to PRESENT.
                extra_ids.add(asset_id)

        # ── Step 6: Persist PRESENT updates ──────────────────────────────────────────────
        if present_ids:
            AuditAsset.objects.filter(
                audit_request=audit_request, asset_id__in=present_ids
            ).update(status=AuditAssetStatus.PRESENT, verified_by=user, verified_at=now, scan_type=scan_type)

        # ── Step 7: Resolve scan location to a Location FK (only if needed) ──────────────
        # _get_nearest_location_id performs a haversine search across all active Location
        # records and returns the nearest one within 100 m.  We call it once and reuse the
        # result for both EXTRA and INVALID writes.
        nearby_location_id = _get_nearest_location_id(latitude, longitude) if (extra_ids or missing_tags) else None

        # ── Step 8: Persist EXTRA updates / creates ───────────────────────────────────────
        if extra_ids:
            # Common fields written to every EXTRA record
            extra_update_fields = dict(
                status=AuditAssetStatus.EXTRA,
                verified_by=user,
                verified_at=now,
                scanned_latitude=latitude,
                scanned_longitude=longitude,
                scanned_location_id=nearby_location_id,
                scan_type=scan_type,
            )

            # 8a. In-scope EXTRA (wrong location) — AuditAsset row already exists, update it.
            #     is_extra_asset is left False so recovery to PRESENT is possible.
            in_scope_extra_ids = extra_ids & in_scope_audit_asset_ids
            if in_scope_extra_ids:
                AuditAsset.objects.filter(
                    audit_request=audit_request, asset_id__in=in_scope_extra_ids
                ).update(**extra_update_fields)

            # 8b. Out-of-scope EXTRA — these assets were never part of this audit.
            #     Split into "seen before in this audit" vs "brand new".
            out_of_scope_extra_ids = extra_ids - in_scope_audit_asset_ids

            # Check which out-of-scope assets already have an AuditAsset row from a
            # previous validate_assets call (so we update rather than duplicate).
            existing_out_of_scope_ids = set(
                AuditAsset.objects.filter(
                    audit_request=audit_request, asset_id__in=out_of_scope_extra_ids
                ).values_list('asset_id', flat=True)
            )
            new_out_of_scope_ids = out_of_scope_extra_ids - existing_out_of_scope_ids

            # Create new AuditAsset rows for assets never seen in this audit before.
            # is_extra_asset=True ensures the in_scope_audit_asset_ids query above will
            # never include these rows on future scans, preventing them from being
            # incorrectly promoted to PRESENT.
            if new_out_of_scope_ids:
                AuditAsset.objects.bulk_create([
                    AuditAsset(
                        audit_request=audit_request,
                        asset_id=aid,
                        is_extra_asset=True,
                        **extra_update_fields,
                    )
                    for aid in new_out_of_scope_ids
                ])

            # Update existing out-of-scope rows; also (re-)set is_extra_asset=True to
            # repair any rows that were created before this guard was in place.
            if existing_out_of_scope_ids:
                AuditAsset.objects.filter(
                    audit_request=audit_request, asset_id__in=existing_out_of_scope_ids
                ).update(is_extra_asset=True, **extra_update_fields)

        # ── Step 9: Persist INVALID creates / updates ────────────────────────────────────
        # Tags that returned no Asset record are completely unknown to AMS.
        # We store them as AuditAsset rows with asset=NULL and the raw scanned_tag string
        # so they can be reviewed and manually resolved later.
        if missing_tags:
            unknown_fields = dict(
                status=AuditAssetStatus.INVALID,
                verified_by=user,
                verified_at=now,
                scanned_latitude=latitude,
                scanned_longitude=longitude,
                scanned_location_id=nearby_location_id,
                scan_type=scan_type,
            )

            # Check whether any of these unknown tags were already recorded in a prior scan.
            # Keyed by scanned_tag for O(1) lookup in the loop below.
            existing_unknown = {
                aa.scanned_tag: aa
                for aa in AuditAsset.objects.filter(
                    audit_request=audit_request,
                    asset__isnull=True,
                    scanned_tag__in=missing_tags,
                )
            }

            new_unknown, update_unknown = [], []
            for tag in missing_tags:
                if tag in existing_unknown:
                    # Seen before — update coordinates and metadata in-place
                    aa = existing_unknown[tag]
                    for k, v in unknown_fields.items():
                        setattr(aa, k, v)
                    update_unknown.append(aa)
                else:
                    # First time this tag has been scanned — create a new record
                    new_unknown.append(AuditAsset(
                        audit_request=audit_request,
                        asset=None,
                        scanned_tag=tag,
                        **unknown_fields,
                    ))

            if new_unknown:
                AuditAsset.objects.bulk_create(new_unknown)
            if update_unknown:
                AuditAsset.objects.bulk_update(
                    update_unknown,
                    ['status', 'verified_by', 'verified_at',
                     'scanned_latitude', 'scanned_longitude', 'scanned_location_id', 'scan_type'],
                )

        # ── Step 10: Re-evaluate and update the overall audit status ─────────────────────
        # e.g. transition from PENDING → IN_PROGRESS once the first asset is verified.
        AuditStatusService.update_status_based_on_verification(audit_request, user)

        return Response({
            'detail': 'Assets validated successfully',
            'scan_type': scan_type,
            'present_count': len(present_ids),
            'extra_count': len(extra_ids),
            'invalid_count': len(missing_tags),
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[HasAuditTaskExecutePermission])
    def close_audit(self, request, pk=None):
        """
        Close an audit: all NO_ACTION assets → NOT_PRESENT, then
        audit → PENDING_REVERIFIER (if re_verifier assigned) or COMPLETED.
        """
        audit_request = self.get_object()

        if audit_request.status not in [AuditStatus.PENDING, AuditStatus.IN_PROGRESS]:
            return Response(
                {"detail": "Audit can only be closed when in PENDING or IN_PROGRESS state."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        not_present_count = AuditAsset.objects.filter(
            audit_request=audit_request,
            status=AuditAssetStatus.NO_ACTION,
        ).update(
            status=AuditAssetStatus.NOT_PRESENT,
            verified_by=request.user,
            verified_at=now,
            scan_type=AuditScanType.SYSTEM,
        )

        if audit_request.re_verifier:
            new_status = AuditStatus.PENDING_REVERIFIER
            comment = "Audit closed manually. All unmarked assets marked as Not Present. Pending re-verification."
            detail_msg = "Audit closed. Pending re-verification by the assigned re-verifier."
        else:
            new_status = AuditStatus.COMPLETED
            comment = "Audit closed manually. All unmarked assets marked as Not Present."
            detail_msg = "Audit closed successfully."

        audit_request.status = new_status
        audit_request.save(update_fields=['status', 'updated_at'])

        AuditStatusHistory.objects.create(
            audit_request=audit_request,
            status=new_status,
            changed_by=request.user,
            comments=comment,
        )

        return Response({
            "detail": detail_msg,
            "not_present_count": not_present_count,
            "status": new_status,
        })


class SpecificAssetAuditConfigViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing specific asset audit configurations.
    
    Provides CRUD operations for specific asset audit configurations.
    """
    queryset = SpecificAssetAuditConfig.objects.select_related(
            'audit_request'
        ).prefetch_related(
            'assets',
            'audit_assets__asset'
        ).all()
    serializer_class = SpecificAssetAuditConfigSerializer
    permission_classes = [HasAuditPermission, IsAuditorOrAssetManager]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['audit_request']
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        """
        queryset = super().get_queryset()
        
        # If the user is a superuser, return all specific asset audit configurations
        if self.request.user.is_superuser:
            return queryset
            
        # If the user is an auditor, return specific asset audit configurations for audit requests assigned to them
        # Check if user has auditor role by name to avoid UUID conversion issues
        is_auditor = False
        if hasattr(self.request.user, 'role_assignments'):
            is_auditor = self.request.user.role_assignments.filter(role__name='auditor').exists()
            
        if is_auditor:
            return queryset.filter(
                audit_request__assigned_auditor=self.request.user
            ) | queryset.filter(
                audit_request__re_verifier=self.request.user
            ) | queryset.filter(
                audit_request__created_by=self.request.user
            )
            
        # If the user is an asset manager, return all specific asset audit configurations
        # Check if user has asset_manager role by name to avoid UUID conversion issues
        is_asset_manager = False
        if hasattr(self.request.user, 'role_assignments'):
            is_asset_manager = self.request.user.role_assignments.filter(role__name='asset_manager').exists()
            
        if is_asset_manager:
            return queryset
            
        # Otherwise, return specific asset audit configurations for audit requests created by the user
        return queryset.filter(audit_request__created_by=self.request.user)


class AuditAssetViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing audit assets.
    
    Provides CRUD operations for audit assets.
    """
    queryset = AuditAsset.objects.select_related(
        'audit_request',
        'audit_request__assigned_auditor',
        'audit_request__re_verifier',
        'audit_request__created_by',
        'asset',
        'asset__location',
        'specific_config',
        'verified_by',
        'reverified_by'
    ).all()
    serializer_class = AuditAssetSerializer
    permission_classes = [HasAuditPermission, IsAuditorOrAssetManager]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    pagination_class = StandardResultsSetPagination
    filterset_class = AuditAssetFilter
    ordering_fields = ['verified_at']
    ordering = ['-verified_at']
    
    def get_queryset(self):
        """
        Filter queryset based on user permissions and audit scope.
        """
        queryset = super().get_queryset()
        
        # Apply audit_request filter if provided in query params
        audit_request_id = self.request.query_params.get('audit_request')
        if audit_request_id:
            try:
                audit_request = AuditRequest.objects.get(id=audit_request_id)

                # Filter based on audit_scope
                if audit_request.audit_scope == AuditScope.SPECIFIC:
                    queryset = queryset.filter(
                        audit_request_id=audit_request_id
                    ).filter(
                        Q(specific_config__isnull=False) | Q(status=AuditAssetStatus.INVALID) | Q(is_extra_asset=True)
                    )
                elif audit_request.audit_scope == AuditScope.DETAILED:
                    # Get detailed config and filter assets based on config criteria
                    try:
                        detailed_config = audit_request.detailed_config
                        asset_filters = Q()

                        if detailed_config.categories:
                            asset_filters &= Q(asset__asset_category_id__in=detailed_config.categories)
                        if detailed_config.locations:
                            asset_filters &= Q(asset__location_id__in=detailed_config.locations)
                        if detailed_config.departments:
                            asset_filters &= Q(asset__department_id__in=detailed_config.departments)
                        if detailed_config.statuses:
                            asset_filters &= Q(asset__asset_status_id__in=detailed_config.statuses)
                        if detailed_config.conditions:
                            asset_filters &= Q(asset__asset_condition_id__in=detailed_config.conditions)

                        queryset = queryset.filter(
                            audit_request_id=audit_request_id,
                            specific_config__isnull=True
                        ).filter(asset_filters | Q(is_extra_asset=True) | Q(status=AuditAssetStatus.INVALID))
                    except DetailedAuditConfig.DoesNotExist:
                        queryset = queryset.filter(audit_request_id=audit_request_id, specific_config__isnull=True)
                else:
                    queryset = queryset.filter(audit_request_id=audit_request_id)
            except AuditRequest.DoesNotExist:
                queryset = queryset.filter(audit_request_id=audit_request_id)
            
        # For users without specific roles, return audit assets where they are assigned_auditor, re_verifier or created by them
        return queryset.filter(
            Q(audit_request__assigned_auditor=self.request.user) |
            Q(audit_request__re_verifier=self.request.user) |
            Q(audit_request__created_by=self.request.user)
        )

    def list(self, request, *args, **kwargs):
        """
        List audit assets with custom filtering and serialization based on client type.
        """
        client = request.headers.get('requesting-client', None)

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        # Collect asset entity IDs for permission checks in is_transferable
        asset_entity_ids = {
            'category_ids': list({a.asset.asset_category_id for a in data_to_serialize if a.asset and a.asset.asset_category_id}),
            'location_ids': list({a.asset.location_id for a in data_to_serialize if a.asset and a.asset.location_id}),
            'department_ids': list({a.asset.department_id for a in data_to_serialize if a.asset and a.asset.department_id}),
            'status_ids': list({a.asset.asset_status_id for a in data_to_serialize if a.asset and a.asset.asset_status_id}),
        }
        serializer_context = {**self.get_serializer_context(), 'asset_entity_ids': asset_entity_ids}

        # Choose serializer based on client and view
        if client == 'mobile':
            serializer = AuditAssetMobileSerializer(data_to_serialize, many=True, context=serializer_context)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True, context=serializer_context)

        # Return paginated or unpaginated response
        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(serializer.data)

        
    @action(detail=True, methods=['post'])
    def mark_present(self, request, pk=None):
        """
        Mark an asset as present.
        """
        audit_asset = self.get_object()
        audit_asset.status = AuditAssetStatus.PRESENT
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()
        
        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)
        
        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)
        
    @action(detail=True, methods=['post'], url_path='present', permission_classes=[HasAuditTaskExecutePermission])
    def present(self, request, pk=None):
        """
        Mark an asset as present with remarks.
        """
        audit_asset = self.get_object()
        audit_request = audit_asset.audit_request

        # Check permissions based on audit type
        if audit_request.audit_type == 'aided':
            # For aided audits, only the assigned auditor can mark assets as present
            if request.user != audit_request.assigned_auditor:
                return Response(
                    {"detail": "Only the assigned auditor can mark assets as present for aided audits."},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            # For self audits, only the creator can mark assets as present
            if request.user != audit_request.created_by:
                return Response(
                    {"detail": "Only the audit creator can mark assets as present for self audits."},
                    status=status.HTTP_403_FORBIDDEN
                )

        audit_asset.status = AuditAssetStatus.PRESENT
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()

        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)

        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_not_present(self, request, pk=None):
        """
        Mark an asset as not present.
        """
        audit_asset = self.get_object()
        audit_asset.status = AuditAssetStatus.NOT_PRESENT
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()
        
        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)
        
        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)
        
    @action(detail=True, methods=['post'], url_path='not-present', permission_classes=[HasAuditTaskExecutePermission])
    def not_present(self, request, pk=None):
        """
        Mark an asset as not present with remarks.
        """
        audit_asset = self.get_object()
        audit_request = audit_asset.audit_request

        # Check permissions based on audit type
        if audit_request.audit_type == 'aided':
            # For aided audits, only the assigned auditor can mark assets as not present
            if request.user != audit_request.assigned_auditor:
                return Response(
                    {"detail": "Only the assigned auditor can mark assets as not present for aided audits."},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            # For self audits, only the creator can mark assets as not present
            if request.user != audit_request.created_by:
                return Response(
                    {"detail": "Only the audit creator can mark assets as not present for self audits."},
                    status=status.HTTP_403_FORBIDDEN
                )

        audit_asset.status = AuditAssetStatus.NOT_PRESENT
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()

        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)

        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_invalid(self, request, pk=None):
        """
        Mark an asset as invalid.
        """
        audit_asset = self.get_object()
        audit_asset.status = AuditAssetStatus.INVALID
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()
        
        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)
        
        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)
        
    @action(detail=True, methods=['post'], url_path='invalid')
    def invalid(self, request, pk=None):
        """
        Mark an asset as invalid with remarks.
        """
        audit_asset = self.get_object()
        audit_asset.status = AuditAssetStatus.INVALID
        audit_asset.verified_by = request.user
        audit_asset.verified_at = timezone.now()
        audit_asset.scan_type = AuditScanType.MANUAL

        # Update remarks if provided in the request
        if 'remarks' in request.data:
            audit_asset.remarks = request.data['remarks']

        audit_asset.save()
        
        # Update audit request status if needed
        AuditStatusService.update_status_based_on_verification(audit_asset.audit_request, request.user)
        
        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)
        
    @action(detail=True, methods=['post'])
    def reverify(self, request, pk=None):
        """
        Re-verify an asset's audit status.
        
        This endpoint allows a re-verifier to confirm or modify the verification status.
        """
        audit_asset = self.get_object()
        audit_request = audit_asset.audit_request
        
        # Check if the user is the assigned re-verifier
        if request.user != audit_request.re_verifier:
            return Response(
                {"detail": "Only the assigned re-verifier can perform re-verification."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if the audit request is in the correct state
        if audit_request.status != AuditStatus.PENDING_REVERIFIER:
            return Response(
                {"detail": "This audit is not in the PENDING_REVERIFIER state."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if the asset has been verified
        if audit_asset.status == AuditAssetStatus.NO_ACTION:
            return Response(
                {"detail": "This asset has not been verified yet."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get the new status from the request
        new_status = request.data.get('status')
        if not new_status or new_status not in [AuditAssetStatus.PRESENT, AuditAssetStatus.NOT_PRESENT, AuditAssetStatus.INVALID]:
            return Response(
                {"detail": "Invalid status. Must be one of: PRESENT, NOT_PRESENT, INVALID."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update the asset status
        previous_status = audit_asset.status
        audit_asset.status = new_status
        audit_asset.reverified_by = request.user
        audit_asset.reverified_at = timezone.now()
        audit_asset.reverification_remarks = request.data.get('remarks', '')
        audit_asset.save()
        
        # Check if all assets have been re-verified
        all_assets = AuditAsset.objects.filter(audit_request=audit_request)
        all_reverified = all(asset.reverified_by is not None for asset in all_assets)
        
        # If all assets have been re-verified, update the audit request status
        if all_reverified:
            audit_request.status = AuditStatus.COMPLETED
            audit_request.save()
            
            # Create a status history entry
            AuditStatusHistory.objects.create(
                audit_request=audit_request,
                status=AuditStatus.COMPLETED,
                changed_by=request.user,
                comments="All assets re-verified, audit completed."
            )
        
        serializer = self.get_serializer(audit_asset)
        return Response(serializer.data)
            


class AuditStatusHistoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing audit status history.
    
    Provides CRUD operations for audit status history entries.
    """
    queryset = AuditStatusHistory.objects.select_related(
        'audit_request',
        'changed_by'
    ).all().order_by('-changed_at')
    serializer_class = AuditStatusHistorySerializer
    permission_classes = [HasAuditPermission, IsAuditorOrAssetManager]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['audit_request', 'status', 'changed_by']
    search_fields = ['comments']
    ordering_fields = ['changed_at']
    ordering = ['-changed_at']
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        """
        queryset = super().get_queryset()
        
        # If the user is a superuser, return all audit status history entries
        if self.request.user.is_superuser:
            return queryset
            
        # If the user is an auditor, return audit status history entries for audit requests assigned to them
        # Check if user has auditor role by name to avoid UUID conversion issues
        is_auditor = False
        if hasattr(self.request.user, 'role_assignments'):
            is_auditor = self.request.user.role_assignments.filter(role__name='auditor').exists()
            
        if is_auditor:
            return queryset.filter(
                audit_request__assigned_auditor=self.request.user
            ) | queryset.filter(
                audit_request__re_verifier=self.request.user
            ) | queryset.filter(
                audit_request__created_by=self.request.user
            )
            
        # If the user is an asset manager, return all audit status history entries
        # Check if user has asset_manager role by name to avoid UUID conversion issues
        is_asset_manager = False
        if hasattr(self.request.user, 'role_assignments'):
            is_asset_manager = self.request.user.role_assignments.filter(role__name='asset_manager').exists()
            
        if is_asset_manager:
            return queryset
            
        # Otherwise, return audit status history entries for audit requests created by the user
        return queryset.filter(audit_request__created_by=self.request.user)


class DetailedAuditConfigViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing detailed audit configurations.
    
    Provides CRUD operations for detailed audit configurations.
    """
    queryset = DetailedAuditConfig.objects.select_related('audit_request').all()
    serializer_class = DetailedAuditConfigSerializer
    permission_classes = [HasAuditPermission, IsAuditorOrAssetManager]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['audit_request']
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        """
        queryset = super().get_queryset()
        
        # If the user is a superuser, return all detailed audit configurations
        if self.request.user.is_superuser:
            return queryset
            
        # If the user is an auditor, return detailed audit configurations for audit requests assigned to them
        # Check if user has auditor role by name to avoid UUID conversion issues
        is_auditor = False
        if hasattr(self.request.user, 'role_assignments'):
            is_auditor = self.request.user.role_assignments.filter(role__name='auditor').exists()
            
        if is_auditor:
            return queryset.filter(
                audit_request__assigned_auditor=self.request.user
            ) | queryset.filter(
                audit_request__re_verifier=self.request.user
            ) | queryset.filter(
                audit_request__created_by=self.request.user
            )
            
        # If the user is an asset manager, return all detailed audit configurations
        # Check if user has asset_manager role by name to avoid UUID conversion issues
        is_asset_manager = False
        if hasattr(self.request.user, 'role_assignments'):
            is_asset_manager = self.request.user.role_assignments.filter(role__name='asset_manager').exists()
            
        if is_asset_manager:
            return queryset
            
        # Otherwise, return detailed audit configurations for audit requests created by the user
        return queryset.filter(audit_request__created_by=self.request.user)
        
    @action(detail=True, methods=['post'])
    def apply_filters(self, request, pk=None):
        """
        Apply filters to find assets that match the detailed audit configuration.
        
        This endpoint creates AuditAsset records for all matching assets.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"Applying filters for detailed audit config {pk}")
        
        detailed_config = self.get_object()
        audit_request = detailed_config.audit_request
        
        logger.info(f"Detailed config: categories={detailed_config.categories}, locations={detailed_config.locations}, departments={detailed_config.departments}, statuses={detailed_config.statuses}, conditions={detailed_config.conditions}")
        
        # Check if the audit request is in a state where assets can be added
        if audit_request.status not in [AuditStatus.PENDING, AuditStatus.IN_PROGRESS]:
            logger.warning(f"Audit request {audit_request.id} is not in PENDING or IN_PROGRESS state")
            return Response(
                {"detail": "Cannot add assets to an audit that is not in PENDING or IN_PROGRESS state."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Apply filters and create audit assets
        count = AssetFilterService.create_audit_assets(audit_request)
        
        logger.info(f"Created {count} audit asset records for audit request {audit_request.id}")
        
        # Automatically apply filters when creating a detailed audit config
        if count == 0:
            logger.warning(f"No assets matched the filters for audit request {audit_request.id}")
            
            # If no assets match the filters, include all assets for the company
            from apps.assets.models import Asset
            company = audit_request.created_by.company
            logger.info(f"Including all assets for company {company.id}")
            
            # Remove existing audit assets for this audit request
            AuditAsset.objects.filter(audit_request=audit_request).delete()
            
            # Create audit assets for all assets in the company
            assets = Asset.objects.filter(company=company)
            new_count = 0
            for asset in assets:
                AuditAsset.objects.create(
                    audit_request=audit_request,
                    asset=asset,
                    status=AuditAssetStatus.NO_ACTION
                )
                new_count += 1
                
            logger.info(f"Created {new_count} audit asset records for all assets in company {company.id}")
            count = new_count
        
        return Response({
            "detail": f"Created {count} audit asset records for matching assets.",
            "count": count
        })
    

# These are skeleton views that will be implemented when models are created
class AuditUserView(viewsets.ModelViewSet):
    """
    List all users or create a new one.
    """
    permission_classes = [HasUserPermission]
    serializer_class = UserDropDownSerializer
    queryset = User.objects.select_related(
        'reporting_manager'
    ).prefetch_related(
        'role_assignments__role',
        'role_assignments__role__permissions__permission'
    ).all()
    filter_backends = [
        IsActiveFilterBackend,
        HasAppAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = UserFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ['username', 'first_name', 'last_name', 'email']

    def get_queryset(self):
        """
        Optionally restricts the returned users to a role which has only execute permission for the audit_task
        """
        queryset = super().get_queryset()

        # Allow only users with execute permission for audit tasks
        from apps.users.models import (
            Role,
            Permission,
            RolePermission,
        )
        from apps.core.enums import PermissionAction, PermissionEntityType

        required_permission = Permission.objects.filter(
                action=PermissionAction.EXECUTE.value, 
                entity_type=PermissionEntityType.AUDIT_TASK.value
                ).first()

        queryset = queryset.filter(
            role_assignments__role__permissions__permission=required_permission
        ).distinct()
  
        return queryset


