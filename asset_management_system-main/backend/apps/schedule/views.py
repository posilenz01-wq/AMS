"""
Views for the schedule app.
"""
import json
from apps.permits.services import PermitService
from apps.core.enums import PermissionAction, PermissionEntityType
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound, PermissionDenied
from apps.core.permissions.role_permissions import IsAuthenticated
from apps.multi_tenancy import transaction
from django.utils.translation import gettext_lazy as _
from django.utils.dateparse import parse_date
from django.db.models import Q
from rest_framework.filters import OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from apps.schedule.models import (
    UserGroupMember,
    Schedule, ScheduleStatus,
    Activity, ActivityCost, ActivityChecklist,
    ActivityStatusHistory, ActivityStatus,
    TrackingType
)
from apps.schedule.serializers import (
    ScheduleCreateSerializer, ScheduleDetailSerializer, ScheduleListSerializer,
    ScheduleUpdateSerializer, ScheduleMobileDropdownSerializer, ScheduleWebDropdownSerializer,
    ActivityListSerializer, ActivityDetailSerializer, ActivityGenerateSerializer,
    ActivityOneOffSerializer
)
from apps.schedule.filters import ActivityFilter
from django.contrib.contenttypes.models import ContentType
from apps.rfid.models import MovementSession, MovementStatus, MovementTracking
from apps.rfid.serializers import MovementSessionSerializer
from apps.master.models import ActivityType
from apps.master.serializers import ActivityTypeSerializer
from apps.assets.models import Asset
from apps.assets.serializers import AssetSerializer
from apps.assets.views import AssetDropdownListView
from apps.core.permissions.role_permissions import (
    HasSchedulePermission,
    HasActivityPermission,
    HasActivityExecutePermission,
    HasAssetPermission
)
from apps.users.models import Permission, User
from apps.users.serializers import UserMobileDropdownSerializer, UserMobileListSerializer, UserWebDropdownSerializer, UserSerializer
from apps.core.permissions.role_access import (
    RoleLocationAccessFilterBackend,
    RoleCategoryAccessFilterBackend,
    RoleStatusVisibilityFilterBackend,
    RoleDepartmentAccessFilterBackend,
)
from apps.core.filters import (
    DisposedAssetFilterBackend,
    OpenTransferAssetFilterBackend,
    OpenDisposalAssetFilterBackend,
    ActiveMovementActivityAssetFilterBackend,
)
from apps.core.storage.utils import handle_documents_from_request
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.core.pagination import StandardResultsSetPagination
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

class ScheduleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Schedule model.
    """
    table_config_name = "schedule"
    queryset = Schedule.objects.all()
    permission_classes = [HasSchedulePermission]
    filter_backends = [
        filters.SearchFilter, 
        filters.OrderingFilter]
    search_fields = ['name', 'description', 'asset__asset_name', 'asset__asset_tag']
    ordering_fields = ['name', 'created_at', 'status', 'activity_type__name', 'location__name']
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return ScheduleCreateSerializer
        elif self.action == 'update' or self.action == 'partial_update':
            return ScheduleUpdateSerializer
        elif self.action == 'list':
            return ScheduleListSerializer
        return ScheduleDetailSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action != 'list':
            return queryset
        params = self.request.query_params
        # Activity type filter (frontend sends "activity_type" for activity_type_id)
        activity_type_id = params.get('activity_type') or params.get('activity_type_id')
        if activity_type_id:
            queryset = queryset.filter(activity_type_id=activity_type_id)
        # Location filter
        location_id = params.get('location_id')
        if location_id:
            queryset = queryset.filter(location_id=location_id)
        # Status filter
        status_filter = params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Legacy is_active support (map to status)
        is_active = params.get('is_active')
        if is_active is not None and is_active != '':
            if is_active.lower() == 'true':
                queryset = queryset.filter(status=ScheduleStatus.ACTIVE)
            else:
                queryset = queryset.filter(status=ScheduleStatus.INACTIVE)
        # Start date range
        start_from = params.get('start_date_from')
        if start_from:
            parsed = parse_date(start_from)
            if parsed:
                queryset = queryset.filter(start_date__gte=parsed)
        start_to = params.get('start_date_to')
        if start_to:
            parsed = parse_date(start_to)
            if parsed:
                queryset = queryset.filter(start_date__lte=parsed)
        # End date range
        end_from = params.get('end_date_from')
        if end_from:
            parsed = parse_date(end_from)
            if parsed:
                queryset = queryset.filter(end_date__gte=parsed)
        end_to = params.get('end_date_to')
        if end_to:
            parsed = parse_date(end_to)
            if parsed:
                queryset = queryset.filter(end_date__lte=parsed)
        # Column-specific search (icontains)
        name_search = params.get('name', '').strip()
        if name_search:
            queryset = queryset.filter(name__icontains=name_search)
        description_search = params.get('description', '').strip()
        if description_search:
            queryset = queryset.filter(description__icontains=description_search)
        asset_name_search = params.get('asset_name', '').strip()
        if asset_name_search:
            queryset = queryset.filter(asset__asset_name__icontains=asset_name_search)
        asset_tag_search = params.get('asset_tag', '').strip()
        if asset_tag_search:
            queryset = queryset.filter(asset__asset_tag__icontains=asset_tag_search)
        user_group_name_search = params.get('user_group_name', '').strip()
        if user_group_name_search:
            queryset = queryset.filter(user_group__name__icontains=user_group_name_search)
        # Avoid N+1 when serializing related fields (ScheduleListSerializer uses these)
        queryset = queryset.select_related('asset', 'location', 'user_group', 'activity_type')
        return queryset

    def perform_create(self, serializer):
        """
        Create a new schedule with the location from the asset if provided.
        """
        with transaction.atomic():
            # Get the asset and its location if asset is provided
            location = None
            if 'asset' in serializer.validated_data and serializer.validated_data['asset']:
                asset = Asset.objects.get(id=serializer.validated_data['asset'].id)
                location = asset.location
            
            # If no location is available, try to get a default location
            if location is None:
                try:
                    # Try to get the first available location
                    from apps.master.models import Location
                    location = Location.objects.first()
                except:
                    # If no location is available, we'll let the database handle it
                    # This will only work if the migrations have been applied
                    pass
            
            # Create the schedule
            schedule = serializer.save(
                location=location,
                created_by=self.request.user,
                updated_by=self.request.user
            )
            
            return schedule

    def perform_update(self, serializer):
        """
        Update a schedule, handling the case where the asset is changed or removed.
        """
        with transaction.atomic():
            # Get the asset and its location if asset is provided
            location = None
            if 'asset' in serializer.validated_data and serializer.validated_data['asset']:
                asset = Asset.objects.get(id=serializer.validated_data['asset'].id)
                location = asset.location
                serializer.validated_data['location'] = location
            elif 'asset' in serializer.validated_data and serializer.validated_data['asset'] is None:
                # If asset is explicitly set to None, try to get a default location
                try:
                    # Try to get the first available location
                    from apps.master.models import Location
                    location = Location.objects.first()
                    serializer.validated_data['location'] = location
                except:
                    # If no location is available, we'll let the database handle it
                    # This will only work if the migrations have been applied
                    pass
            
            serializer.save(updated_by=self.request.user)

    def create(self, request, *args, **kwargs):
        """
        Override create to handle attachments if provided.
        """
        
        # Handle documents from request
        document_ids = handle_documents_from_request(request, 'documents', "document_ids")
        if document_ids is not None:
            request.data['document_ids'] = document_ids

        return super().create(request, *args, **kwargs)
    
    def update(self, request, *args, **kwargs):
        """
        Override update to handle attachments if provided.
        """

        # Handle documents from request
        document_ids = handle_documents_from_request(request, 'documents', "document_ids")
        if document_ids is not None:
            request.data['document_ids'] = document_ids

        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        """
        Override partial_update to handle attachments if provided.
        """

        # Handle documents from request
        document_ids = handle_documents_from_request(request, 'documents', "document_ids")
        if document_ids is not None:
            request.data['document_ids'] = document_ids

        return super().partial_update(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def upload_attachment(self, request, pk=None):
        """
        Upload an attachment to a schedule.
        """
        schedule = self.get_object()

        document_ids = handle_documents_from_request(request, 'documents', "document_ids")
        if document_ids is not None:
            request.data['document_ids'] = document_ids

        GenericDocumentSerializerMixin.handle_documents_for_instance(
            schedule,
            document_ids,
        )

        serializer = ScheduleDetailSerializer(schedule)

        return Response(serializer.data['document_details'], status=status.HTTP_201_CREATED)
        
    @action(detail=True, methods=['delete'])
    def delete_attachment(self, request, pk=None):
        """
        Delete an attachment from a schedule.
        """
        schedule = self.get_object()
        
        document_id = request.query_params.get('document_id')

        from apps.documents.models import Document
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(schedule)
        object_id = schedule.id

        document = Document.objects.filter(
            id=document_id,
            content_type=content_type,
            object_id=object_id
            ).first()
        if not document:
            return Response(
                {'error': _('Document not found')},
                status=status.HTTP_404_NOT_FOUND
            )
        
        document.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def activity_types(self, request):
        """
        Get all activity types.
        """
        # Filter by company if needed (manager already excludes soft-deleted records)
        activity_types = ActivityType.objects.all()
        
        # Apply search if provided
        search = request.query_params.get('search', None)
        if search:
            activity_types = activity_types.filter(name__icontains=search)
            
        serializer = ActivityTypeSerializer(activity_types, many=True)
        return Response(serializer.data)
        
    @action(detail=True, methods=['get'])
    def can_delete(self, request, pk=None):
        """
        Check if a schedule can be deleted.
        A schedule can be deleted if:
        1. It's in DRAFT status, OR
        2. It has no activities generated
        """
        schedule = self.get_object()
        
        # Count activities by status
        activities = Activity.objects.filter(schedule=schedule)
        active_count = activities.filter(status__in=['IN_PROGRESS', 'PAUSED']).count()
        pending_count = activities.filter(status='PENDING').count()
        completed_count = activities.filter(status='COMPLETED').count()
        cancelled_count = activities.filter(status='CANCELLED').count()
        
        total_activities = activities.count()
        
        # Determine if schedule can be deleted
        can_delete = False
        reason = ""
        
        if schedule.status == ScheduleStatus.INACTIVE:
            # Inactive schedules can always be deleted
            can_delete = True
            reason = "Inactive schedule can be deleted"
        elif total_activities == 0:
            # Schedules with no activities can be deleted
            can_delete = True
            reason = "Schedule has no activities and can be deleted"
        else:
            # Schedules with activities cannot be deleted
            can_delete = False
            if active_count > 0 or pending_count > 0:
                reason = "Cannot delete schedule with active or pending activities"
            else:
                reason = "Cannot delete schedule with generated activities"
        
        return Response({
            'canDelete': can_delete,
            'reason': reason,
            'activityCount': {
                'active': active_count,
                'pending': pending_count,
                'completed': completed_count,
                'cancelled': cancelled_count,
                'total': total_activities
            }
        })

    def destroy(self, request, *args, **kwargs):
        """
        Delete a schedule with proper validation.
        Only allow deletion of Draft schedules or schedules with no activities.
        """
        schedule = self.get_object()
        
        # Check if schedule can be deleted using the same logic as can_delete
        activities = Activity.objects.filter(schedule=schedule)
        total_activities = activities.count()
        
        # Determine if schedule can be deleted
        can_delete = False
        error_message = ""
        
        if schedule.status == ScheduleStatus.INACTIVE:
            # Inactive schedules can always be deleted
            can_delete = True
        elif total_activities == 0:
            # Schedules with no activities can be deleted
            can_delete = True
        else:
            # Schedules with activities cannot be deleted
            can_delete = False
            active_count = activities.filter(status__in=['IN_PROGRESS', 'PAUSED']).count()
            pending_count = activities.filter(status='PENDING').count()
            
            if active_count > 0 or pending_count > 0:
                error_message = "Cannot delete schedule with active or pending activities"
            else:
                error_message = "Cannot delete schedule with generated activities"
        
        if not can_delete:
            return Response(
                {'error': error_message},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Proceed with deletion
        return super().destroy(request, *args, **kwargs)
        
    @action(detail=False, methods=['post'], permission_classes=[HasActivityExecutePermission])
    def generate_activities(self, request):
        """
        Generate activities for schedules manually.
        """
        serializer = ActivityGenerateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        schedule_id = serializer.validated_data['schedule_id']
        
        try:
            # Import here to avoid circular imports
            from apps.schedule.services.activity_service import ActivityService
            
            # Generate activity
            activity = ActivityService.generate_activity_for_schedule(
                schedule_id=schedule_id,
                user=request.user
            )
            
            # Return activity details
            activity_serializer = ActivityDetailSerializer(activity)
            return Response(activity_serializer.data, status=status.HTTP_201_CREATED)
            
        except Schedule.DoesNotExist:
            return Response(
                {'error': _('Schedule not found')},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': _('Failed to generate activity: {}').format(str(e))},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ActivityViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Activity model.
    """
    table_config_name = "activity"
    queryset = Activity.objects.all()
    permission_classes = [HasActivityPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]
    filterset_class = ActivityFilter
    search_fields = ['task_id', 'schedule__name', 'activity_type__name', 'asset__asset_name', 'asset__asset_tag', 'location__name']
    ordering_fields = ['due_date', 'status', 'created_at']
    ordering = ['-due_date']
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_serializer_class(self):
        if self.action == 'list':
            return ActivityListSerializer
        return ActivityDetailSerializer
    
    def get_queryset(self):
        """
        Filter activities based on User Group membership.
        Only show activities to users who belong to the selected User Group.

        Note: Additional filtering is handled by ActivityFilter (filterset_class).
        This method handles security-related filtering, query optimization, and general search.
        """
        queryset = super().get_queryset()
        
        # **SECURITY FIX**: Filter activities based on User Group membership
        # Only show activities to users who belong to the activity's user group
        user_group_ids = list(
            UserGroupMember.objects.filter(
                user=self.request.user
            ).values_list('user_group_id', flat=True)
        )

        if user_group_ids:
            queryset = queryset.filter(
                Q(user_group_id__in=user_group_ids) |
                Q(user_group__isnull=True)
            )
        else:
            queryset = queryset.none()

        return queryset
        
    def list(self, request, *args, **kwargs):
        """
        List activities with pagination.
        
        This method implements custom pagination to handle out-of-range page numbers
        gracefully and ensure compatibility with the frontend.
        """
        queryset = self.filter_queryset(self.get_queryset())
        
        # Get total count
        total_count = queryset.count()
        
        # Get pagination parameters
        page_size = int(request.query_params.get('page_size', 10))
        page = int(request.query_params.get('page', 1))
        
        # Calculate total pages
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 1
        
        # Ensure page is within valid range
        if page < 1:
            page = 1
        
        # For empty result sets, always return page 1
        if total_count == 0:
            return Response({
                'count': 0,
                'next': None,
                'previous': None,
                'results': []
            })
        
        # For out-of-range pages, return the last page of results
        if page > total_pages:
            page = total_pages
        
        # Calculate start and end indices
        start = (page - 1) * page_size
        end = min(start + page_size, total_count)
        
        # Get paginated results
        activities = queryset[start:end]

        # Serialize the results
        serializer = self.get_serializer(activities, many=True)
        
        # Build base URL for pagination links
        base_url = request.build_absolute_uri().split('?')[0]
        query_params = request.query_params.copy()
        
        # Calculate next URL
        next_url = None
        if page < total_pages:
            query_params['page'] = str(page + 1)
            query_params['page_size'] = str(page_size)
            next_url = f"{base_url}?{query_params.urlencode()}"
        
        # Calculate previous URL
        previous_url = None
        if page > 1:
            query_params['page'] = str(page - 1)
            query_params['page_size'] = str(page_size)
            previous_url = f"{base_url}?{query_params.urlencode()}"
        
        # Return paginated response
        return Response({
            'count': total_count,
            'next': next_url,
            'previous': previous_url,
            'results': serializer.data
        })
    
        
    @action(detail=False, methods=['post'], permission_classes=[HasActivityExecutePermission])
    def create_one_off(self, request):
        """
        Create one-off activities not associated with a schedule.
        """
        serializer = ActivityOneOffSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Import here to avoid circular imports
            from apps.schedule.services.activity_service import ActivityService
            
            # Create one-off activities
            activities = ActivityService.create_one_off_activity(
                data=serializer.validated_data,
                user=request.user
            )

            for activity in activities:
                PermitService.generate_permit(
                    permit_type="AC",
                    activity=activity,
                    user=request.user,
                )

            
            # Return created activities
            response_data = {
                'message': _('One-off activities created successfully'),
                'count': len(activities),
                'activities': ActivityListSerializer(activities, many=True).data
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': _('Failed to create one-off activities: {}').format(str(e))},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def pending(self, request):
        """
        Get pending activities for the current user.
        """
        # Get user groups that the current user belongs to
        user_groups = UserGroupMember.objects.filter(user=request.user).values_list('user_group_id', flat=True)
        
        if not user_groups:
            return Response({
                'totalCount': 0,
                'page': 1,
                'pageSize': int(request.query_params.get('page_size', 10)),
                'activities': []
            })
        
        # Start with base queryset
        queryset = Activity.objects.filter(
            user_group_id__in=user_groups
        ).exclude(
            status='COMPLETED'
        )
        
        # Apply filters
        user_group_filter = request.query_params.get('user_group_id')
        if user_group_filter:
            if int(user_group_filter) in user_groups:
                queryset = queryset.filter(user_group_id=user_group_filter)
            else:
                return Response(
                    {'error': _('You do not have access to this user group')},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        status_filter = request.query_params.get('status')
        if status_filter:
            valid_statuses = ['PENDING', 'IN_PROGRESS', 'PAUSED']
            if status_filter.upper() in valid_statuses:
                queryset = queryset.filter(status=status_filter.upper())
        
        due_date_filter = request.query_params.get('due_date')
        if due_date_filter:
            due_date_parts = due_date_filter.split(',')
            if len(due_date_parts) == 2:
                queryset = queryset.filter(
                    due_date__gte=due_date_parts[0],
                    due_date__lte=due_date_parts[1]
                )
        
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(task_id__icontains=search) |
                Q(schedule__name__icontains=search) |
                Q(is_one_off=True, task_id__icontains=search)
            )
            
        # Filter by one-off status if provided
        one_off_filter = request.query_params.get('is_one_off')
        if one_off_filter is not None:
            is_one_off = one_off_filter.lower() == 'true'
            queryset = queryset.filter(is_one_off=is_one_off)
        
        # Get total count before pagination
        total_count = queryset.count()
        
        # Apply sorting
        sort_by = request.query_params.get('sort_by', 'due_date')
        sort_order = request.query_params.get('sort_order', 'asc')
        
        valid_sort_fields = ['task_id', 'schedule__name', 'due_date', 'status', 'time_taken']
        if sort_by not in valid_sort_fields:
            sort_by = 'due_date'
        
        if sort_order.lower() == 'desc':
            sort_by = f'-{sort_by}'
        
        queryset = queryset.order_by(sort_by)
        
        # Apply pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        start = (page - 1) * page_size
        end = start + page_size
        
        # Get paginated results
        activities = queryset[start:end]
        
        # Calculate SLA status for each activity
        from django.utils import timezone
        from apps.schedule.models import ActivitySLAStatus
        now = timezone.now()
        today = now.date()
        
        # Serialize and format the results
        result_activities = []
        for activity in activities:
            # Calculate SLA status
            if activity.due_date < today:
                sla_status = ActivitySLAStatus.BREACHED.label
            elif activity.due_date == today:
                sla_status = ActivitySLAStatus.AT_RISK.label
            else:
                sla_status = ActivitySLAStatus.ON_TIME.label
            
            # Calculate time taken
            time_taken = 0
            if activity.start_date:
                if activity.status == 'PAUSED' and activity.pause_date:
                    time_taken = (activity.pause_date - activity.start_date).total_seconds()
                elif activity.status == 'COMPLETED' and activity.completion_date:
                    time_taken = (activity.completion_date - activity.start_date).total_seconds()
                else:
                    time_taken = (now - activity.start_date).total_seconds()
            
            # Format the activity data
            activity_data = {
                'activityId': activity.id,
                'taskId': activity.task_id,
                'scheduleName': activity.schedule.name if activity.schedule else 'One-Off Activity' if activity.is_one_off else '',
                'activityType': {
                    'activityTypeId': activity.activity_type.id if activity.activity_type else None,
                    'name': activity.activity_type.name if activity.activity_type else ''
                },
                'dueDate': activity.due_date,
                'userGroup': {
                    'userGroupId': activity.user_group.id if activity.user_group else None,
                    'name': activity.user_group.name if activity.user_group else ''
                },
                'status': activity.status,
                'timeTaken': int(time_taken),
                'slaStatus': sla_status
            }
            
            if activity.assigned_user:
                activity_data['assignedTo'] = {
                    'userId': activity.assigned_user.id,
                    'name': activity.assigned_user.get_full_name() or activity.assigned_user.username
                }
            
            result_activities.append(activity_data)
        
        return Response({
            'totalCount': total_count,
            'page': page,
            'pageSize': page_size,
            'activities': result_activities
        })
    
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def details(self, request, pk=None):
        """
        Get detailed information about an activity.
        Only allow access if user belongs to the activity's user group.
        """
        activity = self.get_object()
        
        # **SECURITY CHECK**: Ensure user belongs to the activity's user group
        if activity.user_group:
            user_in_group = UserGroupMember.objects.filter(
                user=request.user,
                user_group=activity.user_group
            ).exists()
            
            if not user_in_group:
                return Response(
                    {'error': _('You do not have access to this activity')},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            # If activity has no user group assigned, deny access
            return Response(
                {'error': _('This activity is not assigned to any user group')},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Calculate SLA status
        from django.utils import timezone
        now = timezone.now()
        today = now.date()
        
        if activity.due_date < today:
            sla_status = 'Breached'
        elif activity.due_date == today:
            sla_status = 'AtRisk'
        else:
            sla_status = 'OnTrack'
        
        # Calculate time taken
        time_taken = 0
        if activity.start_date:
            if activity.status == 'PAUSED' and activity.pause_date:
                time_taken = (activity.pause_date - activity.start_date).total_seconds()
            elif activity.status == 'COMPLETED' and activity.completion_date:
                time_taken = (activity.completion_date - activity.start_date).total_seconds()
            else:
                time_taken = (now - activity.start_date).total_seconds()
        
        # Format the response
        serializer = ActivityDetailSerializer(activity)
        data = serializer.data

        # Add additional fields
        data['slaStatus'] = sla_status
        data['timeTaken'] = int(time_taken)

        # TODO(attachment-cleanup): this used to build attachedFiles from ScheduleAttachment
        # (apps.schedule.models), which was removed — it had no writer anywhere in the codebase,
        # so this was already always an empty list in practice. Real schedule attachments live via
        # DocumentModelMixin now (activity.schedule.get_all_documents()); wire that up here if
        # attachedFiles needs to carry real data.
        data['attachedFiles'] = []

        return Response(data)
    
    @action(detail=True, methods=['post'], permission_classes=[HasActivityExecutePermission])
    def update_vehicle(self, request, pk=None):
        """
        Update the vehicle for an activity with movement tracking. This is
        the ONLY authenticated entry point for vehicle reassignment (the
        generic activity update endpoint keeps `vehicle` read-only - see
        ActivityDetailSerializer.Meta.read_only_fields) - it delegates to
        update_activity_vehicle(), a plain function that is not itself bound
        to a URL (see its definition further down this file), after the
        check below passes.

        Only the user who started the activity (activity.assigned_user) may
        reassign its vehicle - not any other member of the activity's user
        group, and not before the activity has been started.
        """
        activity = self.get_object()

        if activity.assigned_user_id is None or activity.assigned_user_id != request.user.id:
            return Response(
                {'error': _('Only the user who started this activity can update its vehicle.')},
                status=status.HTTP_403_FORBIDDEN
            )

        activity = update_activity_vehicle(activity, request.data.get('vehicle_id'))
        serializer = ActivityDetailSerializer(activity)
        return Response(serializer.data)
        
    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve a single activity.
        Only allow access if user belongs to the activity's user group.
        """
        activity = self.get_object()
        
        # **SECURITY CHECK**: Ensure user belongs to the activity's user group
        if activity.user_group:
            user_in_group = UserGroupMember.objects.filter(
                user=request.user,
                user_group=activity.user_group
            ).exists()
            
            if not user_in_group:
                return Response(
                    {'error': _('You do not have access to this activity')},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            # If activity has no user group assigned, deny access
            return Response(
                {'error': _('This activity is not assigned to any user group')},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[HasActivityExecutePermission])
    def complete(self, request, pk=None):
        """
        Complete an activity.
        Only allow completion if user belongs to the activity's user group.
        """
        activity = self.get_object()
        
        # **SECURITY CHECK**: Ensure user belongs to the activity's user group
        if activity.user_group:
            user_in_group = UserGroupMember.objects.filter(
                user=request.user,
                user_group=activity.user_group
            ).exists()
            
            if not user_in_group:
                return Response(
                    {'error': _('You do not have access to this activity')},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            # If activity has no user group assigned, deny access
            return Response(
                {'error': _('This activity is not assigned to any user group')},
                status=status.HTTP_403_FORBIDDEN
            )

        document_ids = handle_documents_from_request(request, 'documents', 'document_ids')

        if document_ids is not None:
            request.data['document_ids'] = document_ids

        # remove the documents from the request data else it will interfere with validation
        data = request.data.copy()
        if 'documents' in data:
            data.pop('documents')

        # check for the str instance and convert using json.loads
        # Form data Sanitization due to document mgmt
        for key, value in data.items():
            if isinstance(value, str):
                try:
                    data[key] = json.loads(value)
                except json.JSONDecodeError:
                    pass

        # Activity must be IN_PROGRESS before completion (started via the start action)
        if activity.status != 'IN_PROGRESS':
            return Response(
                {'error': _('Only activities in In Progress status can be completed')},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if activity is assigned to the current user
        if activity.assigned_user != request.user and not request.user.is_staff:
            return Response(
                {'error': _('You can only complete activities assigned to you')},
                status=status.HTTP_403_FORBIDDEN
            )

        # Check if force complete flag is set
        force_complete = data.get('force_complete', False)

        # Movement-tracked activities must show a check-in scan before they can
        # be closed normally - a scheduled (non-one-off) activity also requires
        # a check-out scan, but a one-off activity's Force Closure rule only
        # gates on check-in (per the RFID enhancement spec's One-Off Activity
        # section). Missing steps are allowed through, but only via
        # force_complete=true when they're actually blocking - and whenever a
        # step is missing (blocking or not), a MovementSession row is written
        # for it below (movement_status=FORCE_*, force_closed_by/
        # force_closure_comments set) so the activity's movement_sessions
        # history actually shows what was skipped - mirrors
        # AssetTransferRequestViewSet.force_checkout/force_checkin.
        missing_steps = []
        blocking_steps = []
        if activity.movement_tracking_required:
            sessions = MovementSession.objects.filter(
                entity_type=ContentType.objects.get_for_model(Activity),
                entity_id=activity.id,
                is_authorized=True,
            ).values_list('movement_status', flat=True)
            has_checkout = any(s in (MovementStatus.CHECKOUT, MovementStatus.FORCE_CHECKOUT) for s in sessions)
            has_checkin = any(s in (MovementStatus.CHECKIN, MovementStatus.FORCE_CHECKIN) for s in sessions)

            if not has_checkout:
                missing_steps.append(MovementStatus.FORCE_CHECKOUT)
                if not activity.is_one_off:
                    blocking_steps.append(MovementStatus.FORCE_CHECKOUT)
            if not has_checkin:
                missing_steps.append(MovementStatus.FORCE_CHECKIN)
                blocking_steps.append(MovementStatus.FORCE_CHECKIN)

            if blocking_steps and not force_complete:
                missing_labels = [
                    'check-out' if step == MovementStatus.FORCE_CHECKOUT else 'check-in'
                    for step in blocking_steps
                ]
                return Response(
                    {
                        "detail": _(
                            "Missing %(missing)s scan for this activity. "
                            "Use force_complete=true with comments to complete it anyway."
                        ) % {"missing": " and ".join(missing_labels)},
                        "force_complete_required": True,
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        validation_errors = self._validate_completion_data(activity, data)
        if validation_errors:
            return Response(
                {'errors': validation_errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Start transaction
        with transaction.atomic():
            # Get comments from request
            comments = data.get('comments', '')

            # Update activity status and timestamps
            from django.utils import timezone
            now = timezone.now()

            activity.status = 'COMPLETED'
            activity.completion_date = now
            activity.comments = comments
            
            # Calculate time taken
            time_taken = self._calculate_time_taken(activity)
            activity.time_taken = time_taken
            
            activity.save()

            if missing_steps:
                self._record_activity_force_closure(activity, missing_steps, request.user, comments)

            # Update cost entries if provided
            if 'costs' in data:
                for cost_data in data['costs']:
                    try:
                        cost = ActivityCost.objects.get(
                            id=cost_data['activityCostId'],
                            activity=activity,
                        )
                        cost.value = cost_data['value']
                        cost.updated_by = request.user
                        cost.save()
                    except (ActivityCost.DoesNotExist, KeyError):
                        pass
            
            # Update checklist entries if provided
            if 'checklist' in data:
                for checklist_data in data['checklist']:
                    try:
                        checklist_item = ActivityChecklist.objects.get(
                            id=checklist_data['activityChecklistId'],
                            activity=activity,
                        )
                        checklist_item.is_completed = checklist_data['isCompleted']
                        if checklist_item.is_completed:
                            checklist_item.completed_at = now
                            checklist_item.completed_by = request.user
                        checklist_item.save()
                    except (ActivityChecklist.DoesNotExist, KeyError):
                        pass
            
            # Handle document attachments if provided
            if document_ids is not None and document_ids:
                GenericDocumentSerializerMixin.handle_documents_for_instance(
                    activity,
                    document_ids,
                )
            
            # Restore asset owner to the original owner captured at start time
            self._restore_asset_owner(activity)

            # Create status history record
            ActivityStatusHistory.objects.create(
                activity=activity,
                status='COMPLETED',
                changed_by=request.user,
                comments=comments
            )

        # Return updated activity
        serializer = ActivityDetailSerializer(activity)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='movement-sessions')
    def movement_sessions(self, request, pk=None):
        """
        The RFID checkin/checkout audit trail for this activity (including
        force-closed steps recorded by complete()), newest first - mirrors
        AssetTransferRequestViewSet.movement_sessions. Satisfies the RFID
        enhancement spec's "history must show movement details" rule for
        Force Closure.
        """
        activity = self.get_object()
        content_type = ContentType.objects.get_for_model(Activity)
        sessions = MovementSession.objects.filter(
            entity_type=content_type, entity_id=activity.id,
        ).select_related(
            'asset', 'vehicle', 'reader', 'reader__location', 'force_closed_by',
        ).order_by('-created_at')

        serializer = MovementSessionSerializer(sessions, many=True)
        return Response(serializer.data)

    def _check_activity_execute_access(self, activity, user, action_label):
        """
        Shared precondition for force_checkout()/force_checkin(): the
        requesting user must belong to the activity's user group and be
        either its assigned user or staff - the same access rule complete()
        applies inline. Raises PermissionDenied (-> 403) when access is not
        allowed. `action_label` (e.g. "check out") only affects the
        assigned-user error text.
        """
        if not activity.user_group:
            raise PermissionDenied(_('This activity is not assigned to any user group'))
        if not UserGroupMember.objects.filter(user=user, user_group=activity.user_group).exists():
            raise PermissionDenied(_('You do not have access to this activity'))
        if activity.assigned_user != user and not user.is_staff:
            raise PermissionDenied(
                _('You can only %(action)s activities assigned to you') % {'action': action_label}
            )

    def _get_activity_movement_flags(self, activity):
        """Return (has_checkout, has_checkin) from this activity's authorized MovementSession rows."""
        content_type = ContentType.objects.get_for_model(Activity)
        sessions = MovementSession.objects.filter(
            entity_type=content_type, entity_id=activity.id, is_authorized=True,
        ).values_list('movement_status', flat=True)
        has_checkout = any(s in (MovementStatus.CHECKOUT, MovementStatus.FORCE_CHECKOUT) for s in sessions)
        has_checkin = any(s in (MovementStatus.CHECKIN, MovementStatus.FORCE_CHECKIN) for s in sessions)
        return has_checkout, has_checkin

    @action(detail=True, methods=['post'], url_path='force-checkout', permission_classes=[HasActivityExecutePermission])
    def force_checkout(self, request, pk=None):
        """
        Force-record this activity's check-out step without waiting for an
        RFID exit scan - the Activity-side analogue of
        AssetTransferRequestViewSet.force_checkout. Unlike the force-closure
        that complete() performs for whatever steps are still missing at
        completion time, this can be called as soon as the asset has
        physically left, independently of completing the activity.
        """
        activity = self.get_object()

        self._check_activity_execute_access(activity, request.user, _('check out'))

        if activity.status != 'IN_PROGRESS':
            raise ValidationError(_('Only in-progress activities can be checked out.'))

        if not activity.movement_tracking_required:
            raise ValidationError(_('Movement tracking is not enabled for this activity.'))

        comments = (request.data.get('comments') or '').strip()
        if not comments:
            raise ValidationError(_('Comments are required to force a check-out.'))

        has_checkout, _has_checkin = self._get_activity_movement_flags(activity)
        if has_checkout:
            raise ValidationError(_('This activity has already been checked out.'))

        self._record_activity_force_closure(activity, [MovementStatus.FORCE_CHECKOUT], request.user, comments)

        serializer = ActivityDetailSerializer(activity)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='force-checkin', permission_classes=[HasActivityExecutePermission])
    def force_checkin(self, request, pk=None):
        """
        Force-record this activity's check-in step without waiting for an
        RFID entry scan - the Activity-side analogue of
        AssetTransferRequestViewSet.force_checkin. A one-off activity may
        check in without a prior check-out (mirrors the same exception
        complete() applies via ActivityStatus semantics); any other activity
        must be checked out first.
        """
        activity = self.get_object()

        self._check_activity_execute_access(activity, request.user, _('check in'))

        if activity.status != 'IN_PROGRESS':
            raise ValidationError(_('Only in-progress activities can be checked in.'))

        if not activity.movement_tracking_required:
            raise ValidationError(_('Movement tracking is not enabled for this activity.'))

        comments = (request.data.get('comments') or '').strip()
        if not comments:
            raise ValidationError(_('Comments are required to force a check-in.'))

        has_checkout, has_checkin = self._get_activity_movement_flags(activity)
        if has_checkin:
            raise ValidationError(_('This activity has already been checked in.'))
        if not has_checkout and not activity.is_one_off:
            raise ValidationError(_('This activity must be checked out before it can be checked in.'))

        self._record_activity_force_closure(activity, [MovementStatus.FORCE_CHECKIN], request.user, comments)

        serializer = ActivityDetailSerializer(activity)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[HasActivityExecutePermission])
    def start(self, request, pk=None):
        """
        Start an activity. Assigns the activity to the requesting user and transfers
        asset ownership to them for the duration of the activity.
        Any authenticated user can start an activity regardless of user group membership.
        """
        activity = self.get_object()

        if activity.status != 'PENDING':
            return Response(
                {'error': _('Only pending activities can be started')},
                status=status.HTTP_400_BAD_REQUEST
            )

        if activity.assigned_user is not None:
            return Response(
                {'error': _('Activity has already been started')},
                status=status.HTTP_400_BAD_REQUEST
            )

        if activity.asset_id:
            from apps.assets.concurrency_service import AssetConcurrencyService

            # Block if another IN_PROGRESS/PAUSED activity exists for the same asset
            if AssetConcurrencyService.open_activity_asset_ids(
                [activity.asset_id], exclude_activity_id=activity.pk
            ):
                return Response(
                    {'error': _('Another activity for this asset is already in progress')},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Block if asset has an active transfer request
            if AssetConcurrencyService.open_transfer_asset_ids([activity.asset_id]):
                return Response(
                    {'error': _('This asset has a pending transfer request. Please complete or cancel it before starting an activity.')},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Block if asset has an active disposal request
            if AssetConcurrencyService.open_disposal_asset_ids([activity.asset_id]):
                return Response(
                    {'error': _('This asset has a pending disposal request. Please complete or cancel it before starting an activity.')},
                    status=status.HTTP_400_BAD_REQUEST
                )

        from django.utils import timezone
        with transaction.atomic():
            activity.assigned_user = request.user
            activity.start_date = timezone.now()
            activity.status = 'IN_PROGRESS'

            if activity.asset:
                activity.original_asset_owner = activity.asset.assigned_to
                activity.asset.assigned_to = request.user
                activity.asset.save(update_fields=['assigned_to'])

            activity.save()

            ActivityStatusHistory.objects.create(
                activity=activity,
                status='IN_PROGRESS',
                changed_by=request.user,
            )

        serializer = ActivityDetailSerializer(activity)
        return Response(serializer.data)

    def _restore_asset_owner(self, activity):
        """Restore asset.assigned_to to the value captured when the activity was started."""
        if activity.asset:
            activity.asset.assigned_to = activity.original_asset_owner
            activity.asset.save(update_fields=['assigned_to'])

    def _record_activity_force_closure(self, activity, missing_steps, user, comments):
        """
        Writes the MovementSession audit row(s) a real RFID scan would have
        written for each step missing at completion time - mirrors
        TransferStatusAutomationService._record_force_closure. Called from
        complete() whenever any step is missing, whether or not that step
        was actually blocking completion (a one-off activity's missing
        check-out doesn't block, but is still recorded here).
        """
        if activity.tracking_type == TrackingType.VEHICLE:
            if activity.vehicle_id is None:
                return
            entity = activity.vehicle
            movement_type = MovementTracking.VEHICLE
            asset, vehicle = None, activity.vehicle
        else:
            if activity.asset_id is None:
                return
            entity = activity.asset
            movement_type = MovementTracking.ASSET
            asset, vehicle = activity.asset, None

        from django.utils import timezone

        content_type = ContentType.objects.get_for_model(Activity)
        now = timezone.now()
        sessions = [
            MovementSession(
                entity_type=content_type, entity_id=activity.id, asset=asset, vehicle=vehicle,
                movement_type=movement_type, movement_status=step, reader=None, transaction=None,
                scanned_at=now, is_authorized=True, company=entity.company,
                force_closed_by=user, force_closure_comments=comments,
            )
            for step in missing_steps
        ]
        MovementSession.objects.bulk_create(sessions)

    def _validate_completion_data(self, activity, data):
        """
        Validate completion data.
        """
        errors = []
        
        # Validate comments
        if 'comments' not in data or not data['comments']:
            errors.append("Completion comments are required")
        
        # Validate costs if activity type requires payment
        if activity.activity_type.payment_required:
            # Get mandatory cost items
            mandatory_costs = ActivityCost.objects.filter(
                activity=activity,
                cost_template_item__is_mandatory=True
            )
            
            # Check if all mandatory costs are provided
            if 'costs' in data:
                provided_cost_ids = {cost['activityCostId'] for cost in data['costs'] if 'activityCostId' in cost}
                
                for cost in mandatory_costs:
                    if str(cost.id) not in provided_cost_ids:
                        errors.append(f"Cost value for '{cost.label}' is required")
                    else:
                        # Find the provided cost
                        provided_cost = next((c for c in data['costs'] if c.get('activityCostId') == str(cost.id)), None)
                        if not provided_cost or 'value' not in provided_cost or provided_cost['value'] is None:
                            errors.append(f"Cost value for '{cost.label}' is required")
            else:
                if mandatory_costs.exists():
                    errors.append("Cost values are required")
        
        # Validate checklist if activity type requires checklist
        if activity.activity_type.checklist_required:
            # Get all checklist items
            checklist_items = ActivityChecklist.objects.filter(activity=activity)
            
            # Check if all checklist items are addressed
            if 'checklist' in data:
                provided_checklist_ids = {item['activityChecklistId'] for item in data['checklist'] if 'activityChecklistId' in item}
                
                for item in checklist_items:
                    if str(item.id) not in provided_checklist_ids:
                        errors.append(f"Checklist item '{item.label}' must be completed")
            else:
                if checklist_items.exists():
                    errors.append("Checklist items must be completed")
        
        # Validate attachments if activity type requires file upload
        if activity.activity_type.file_upload_required:
            existing_documents = activity.documents.count()
            new_documents = 'document_ids' in data and data['document_ids']
            
            if not existing_documents and not new_documents:
                errors.append("At least one file attachment is required")
        return errors

    def _calculate_time_taken(self, activity):
        """
        Calculate the total time taken for an activity in minutes, excluding paused periods.
        """
        if not activity.start_date:
            return 0
        
        # Calculate total time from start to completion
        from django.utils import timezone
        now = timezone.now()
        end_time = activity.completion_date or now
        total_seconds = (end_time - activity.start_date).total_seconds()
        
        # Subtract paused duration
        total_seconds -= activity.total_paused_duration
        
        # Convert to minutes and round
        return max(0, round(total_seconds / 60))
        
    # movement_history and force_completed_report actions were removed along with
    # the ActivityMovementHistory model they served (see apps/schedule/models.py).
    # Their URLs (urls.py) have also been removed - both now correctly 404 rather
    # than the force-completed-report route's old AttributeError/500. The
    # movement-sessions action above is the MovementSession-based replacement for
    # activity movement history; a dedicated force-completed audit report would
    # need to be rebuilt on top of MovementSession if still needed.

    @action(detail=False, methods=['get'], url_path='executable_users')
    def executable_users(self, request):
        """
        Get users filtered by Audit Execute task Permission.
        """        
        # Get query parameters
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)        
                        
        try:
            # Verify that the permission exists with the Execute Audit task name
            permission = Permission.objects.filter(
                action=PermissionAction.EXECUTE.value, 
                entity_type=PermissionEntityType.AUDIT_TASK.value
                ).first()
        except Permission.DoesNotExist:
            return Response({'detail': 'Permission with name Execute Audit task does not exist.'},status=status.HTTP_404_NOT_FOUND)
        
        # Get all users who have roles with this permission. Profile-only users
        # (has_app_access=False) are left out: AuditRequestSerializer rejects
        # them as auditors, so listing them only leads to a failed save.
        users_queryset = User.objects.filter(
            role_assignments__role__permissions__permission_id=permission.id,
            is_active=True,
            has_app_access=True,
        ).distinct()
        
        # Apply pagination
        page = self.paginate_queryset(users_queryset)
        
        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else users_queryset
        
        if client == 'mobile':
            if view == 'short':
                serializer = UserMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = UserMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = UserWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = UserSerializer(data_to_serialize, many=True)
        
        # Return paginated response
        if page is not None:
            return self.get_paginated_response(serializer.data)
        
        return Response(serializer.data)


class AssetSearchViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for searching assets. Backs the asset-selection picker on the
    Schedule create/edit forms - assets already mid-transfer, mid-disposal,
    or tied to an open movement-tracked Activity are excluded up front so
    they're never offered as selectable for a new schedule, mirroring
    TransferableAssetView's exclusion rules for the transfer picker.
    """
    serializer_class = AssetSerializer
    permission_classes = [HasAssetPermission]
    queryset = Asset.objects.all()
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DisposedAssetFilterBackend,
        OpenTransferAssetFilterBackend,
        OpenDisposalAssetFilterBackend,
        ActiveMovementActivityAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ['asset_name', 'asset_tag', 'serial_number', 'description']
    
    def get_queryset(self):
        """
        Override get_queryset to implement custom search logic for better partial matching.
        """
        queryset = super().get_queryset()
        
        # Get search parameter
        search_query = self.request.query_params.get('search', None)
        
        if search_query:
            # Apply custom search logic with case-insensitive partial matching
            from django.db.models import Q
            
            # Split search query into words for better matching
            search_terms = search_query.strip().split()
            
            if search_terms:
                # Create Q objects for each search term
                search_conditions = Q()
                
                for term in search_terms:
                    term_condition = (
                        Q(asset_name__icontains=term) |
                        Q(asset_tag__icontains=term) |
                        Q(serial_number__icontains=term) |
                        Q(description__icontains=term)
                    )
                    
                    # For the first term, use OR logic, for subsequent terms use AND logic
                    if not search_conditions:
                        search_conditions = term_condition
                    else:
                        search_conditions &= term_condition
                
                # Apply the search conditions
                queryset = queryset.filter(search_conditions)

        return queryset.distinct()


class SchedulableAssetDropdownView(AssetDropdownListView):
    """
    Dedicated asset-selection dropdown for creating a Schedule or a one-off
    Activity. Identical to AssetDropdownListView (same permission, pagination,
    search and serializer behaviour) except assets already mid-transfer,
    mid-disposal, or tied to an open movement-tracked Activity are excluded
    up front, mirroring TransferableAssetView's exclusion rules for the
    transfer picker. Kept as its own endpoint rather than changing
    AssetDropdownListView itself, since that view is also used by unrelated
    pickers (parent-asset selection, report filters) that must keep seeing
    every asset.
    """
    filter_backends = AssetDropdownListView.filter_backends + [
        OpenTransferAssetFilterBackend,
        OpenDisposalAssetFilterBackend,
        ActiveMovementActivityAssetFilterBackend,
    ]


def update_activity_vehicle(activity, vehicle_id):
    """
    Update the vehicle for an activity with movement tracking enabled.
    Callers must fetch the activity and perform their own
    authentication/permission/assigned-user checks before calling this - see
    ActivityViewSet.update_vehicle, the only caller.
    """
    if not vehicle_id:
        raise ValidationError({'vehicle_id': _("Vehicle ID is required")})

    # Check if activity has movement tracking enabled and is of type VEHICLE
    if not activity.movement_tracking_required or activity.tracking_type != TrackingType.VEHICLE:
        raise ValidationError({'activity': _("This activity does not have vehicle tracking enabled")})

    # Check if activity is already completed
    if activity.status == ActivityStatus.COMPLETED:
        raise ValidationError({'activity': _("Cannot update vehicle for a completed activity")})

    # Validate vehicle exists
    from apps.rfid.models import Vehicle
    try:
        vehicle = Vehicle.objects.get(id=vehicle_id)
    except Vehicle.DoesNotExist:
        raise NotFound(_("Vehicle not found"))

    # Validate vehicle is available (not in another active transfer or activity)
    from apps.rfid.services import RFIDMovementValidationService
    is_valid, error_message = RFIDMovementValidationService.validate_vehicle_for_movement_tracking(vehicle)
    if not is_valid:
        raise ValidationError({'vehicle_id': error_message})

    # Update activity with new vehicle
    with transaction.atomic():
        activity.vehicle = vehicle
        activity.save()

        # Create status history record without user reference
        ActivityStatusHistory.objects.create(
            activity=activity,
            status=activity.status,
            comments=f"Vehicle updated to {vehicle.name}"
        )

    return activity
    

# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class ScheduleDropdownListView(generics.ListAPIView):
    """
    ViewSet for Schedule model.
    """
    queryset = Schedule.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    search_fields = ['name', 'description', 'asset__asset_name', 'asset__asset_tag']
    ordering_fields = ['name', 'created_at', 'status', 'activity_type__name']
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return ScheduleMobileDropdownSerializer
        else:
            return ScheduleWebDropdownSerializer


#  Need to confirm whether we need dropdown enpoint for Activities  
