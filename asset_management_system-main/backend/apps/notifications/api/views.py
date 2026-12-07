"""
Views for the notifications API.
"""

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from apps.core.permissions.role_permissions import IsAuthenticated, IsAdminUser
from apps.core.pagination import StandardResultsSetPagination

from apps.notifications.models import (
    Notification,
    NotificationStatus,
    NotificationPreference,
    NotificationType,
    NotificationChannel
)
from apps.notifications.serializers import (
    NotificationListSerializer,
    NotificationPreferenceSerializer,
    NotificationPreferenceUpdateSerializer,
    NotificationChannelSerializer,
    NotificationGlobalStatusSerializer,
    NotificationGlobalStatusUpdateSerializer,
)
from apps.notifications.services import NotificationService
from django.db.models import Count, Case, When, IntegerField
from apps.notifications.filters import NotificationFilter


class NotificationListView(generics.ListAPIView):
    """
    List all notifications for the current user.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    serializer_class = NotificationListSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = NotificationFilter
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """
        Get notifications for the current user.
        """
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')

    def list(self, request, *args, **kwargs):
        """
        List notifications with pagination.
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        data_to_serialize = page if page is not None else queryset
        serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(serializer.data)


class NotificationUnreadListView(NotificationListView):
    """
    List unread notifications for the current user.
    """
    def get_queryset(self):
        """
        Get unread notifications for the current user.
        """
        return Notification.objects.filter(
            user=self.request.user,
            status=NotificationStatus.DELIVERED
        ).order_by('-created_at')


class NotificationUnreadCountView(generics.GenericAPIView):
    """
    Get the count of unread notifications for the current user.
    Optionally filter by notification type.
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = NotificationFilter

    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user,
            status=NotificationStatus.DELIVERED
        ).order_by('-created_at')

    def get(self, request, *args, **kwargs):
        """
        Get the count of unread notifications.
        """
        # Get notification type filter from query params
        notification_type = request.query_params.get('notification_type')
        
        # Base query for unread notifications
        base_query = Q(user=request.user, status=NotificationStatus.DELIVERED)
        
        if notification_type:
            # If filtering by specific type, just get the count
            query = base_query & Q(notification_type=notification_type)
            count = Notification.objects.filter(query).count()
            type_breakdown = {}
        else:
            # Optimize: Get both total count and type breakdown in a single query
            # Use conditional aggregation to count each notification type
            type_aggregations = {}
            for type_choice, _ in NotificationType.choices:
                type_aggregations[f'count_{type_choice}'] = Count(
                    Case(
                        When(notification_type=type_choice, then=1),
                        output_field=IntegerField(),
                    )
                )
            
            # Execute single query with all aggregations
            result = Notification.objects.filter(base_query).aggregate(
                total_count=Count('id'),
                **type_aggregations
            )
            
            # Extract results
            count = result['total_count']
            type_breakdown = {}
            for type_choice, _ in NotificationType.choices:
                type_count = result[f'count_{type_choice}']
                if type_count > 0:
                    type_breakdown[type_choice] = type_count
        
        return Response({
            'count': count,
            'type_breakdown': type_breakdown
        })


class NotificationMarkReadView(APIView):
    """
    Mark a notification as read.
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk, *args, **kwargs):
        """
        Mark a notification as read.
        """
        try:
            notification = Notification.objects.get(id=pk, user=request.user)
            notification.mark_as_read()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Notification.DoesNotExist:
            return Response(
                {'error': 'Notification not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class NotificationMarkAllReadView(APIView):
    """
    Mark all notifications as read.
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, *args, **kwargs):
        """
        Mark all notifications as read.
        """
        count = NotificationService.mark_notifications_as_read(request.user)
        return Response({'count': count}, status=status.HTTP_200_OK)


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    """
    Per-type notification preference CRUD with channel toggle and global enable/disable.
    """
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        return NotificationPreference.objects.filter(
            user=self.request.user
        ).order_by('notification_type')

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return NotificationPreferenceUpdateSerializer
        if self.action == 'update_channels':
            return NotificationChannelSerializer
        if self.action == 'global_status':
            return NotificationGlobalStatusUpdateSerializer if self.request.method == 'PUT' else NotificationGlobalStatusSerializer
        return NotificationPreferenceSerializer

    def list(self, request, *args, **kwargs):
        NotificationService.get_user_preferences(request.user)
        return super().list(request, *args, **kwargs)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    @action(detail=True, methods=['patch'], url_path='channels')
    def update_channels(self, request, pk=None):
        """
        Merge-patch channel flags for one preference.
        Only fields present in the request body are changed.
        """
        preference = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        current = set(preference.channels or [])
        channel_map = {
            'in_app': NotificationChannel.IN_APP,
            'email':  NotificationChannel.EMAIL,
            'sms':    NotificationChannel.SMS,
            'push':   NotificationChannel.PUSH,
        }
        for field_name, channel_value in channel_map.items():
            if field_name in serializer.validated_data:
                if serializer.validated_data[field_name]:
                    current.add(channel_value)
                else:
                    current.discard(channel_value)

        preference.channels = list(current)
        preference.updated_by = request.user
        preference.save(update_fields=['channels', 'updated_by'])

        return Response(NotificationPreferenceSerializer(preference).data)

    @action(detail=False, methods=['get', 'put'], url_path='global-status')
    def global_status(self, request):
        """
        GET  — per-channel aggregate status + overall enabled/disabled/partial state.
        PUT  — bulk merge-patch channels across all preference types; unlisted channels unchanged.
        """
        qs = self.get_queryset()

        _channel_map = {
            'in_app': NotificationChannel.IN_APP,
            'email':  NotificationChannel.EMAIL,
            'sms':    NotificationChannel.SMS,
            'push':   NotificationChannel.PUSH,
        }

        if request.method == 'GET':
            preferences = list(qs)
            total = len(preferences)
            enabled_count = sum(1 for p in preferences if p.enabled)

            if total == 0 or enabled_count == 0:
                computed = 'disabled'
            elif enabled_count == total:
                computed = 'enabled'
            else:
                computed = 'partial'

            channel_status = {}
            for field_name, channel_value in _channel_map.items():
                on_count = sum(1 for p in preferences if channel_value in (p.channels or []))
                if on_count == 0:
                    channel_status[field_name] = 'disabled'
                elif on_count == total:
                    channel_status[field_name] = 'enabled'
                else:
                    channel_status[field_name] = 'partial'

            return Response(NotificationGlobalStatusSerializer({
                'status': computed,
                'total': total,
                'enabled_count': enabled_count,
                'channels': channel_status,
            }).data)

        # PUT — merge-patch channels globally
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        preferences = list(qs)
        for preference in preferences:
            current = set(preference.channels or [])
            for field_name, channel_value in _channel_map.items():
                if field_name in serializer.validated_data:
                    if serializer.validated_data[field_name]:
                        current.add(channel_value)
                    else:
                        current.discard(channel_value)
            preference.channels = list(current)
            preference.updated_by = request.user

        if preferences:
            NotificationPreference.objects.bulk_update(preferences, ['channels', 'updated_by'])

        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationTestView(APIView):
    """
    Send a test notification.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """
        Send a test notification.
        """
        notification_type = request.data.get('notification_type', NotificationType.CUSTOM)
        channel = request.data.get('channel', NotificationChannel.IN_APP)
        
        # Create a test context
        context_data = {
            'user': {
                'first_name': request.user.first_name or request.user.username,
                'last_name': request.user.last_name or '',
                'email': request.user.email
            },
            'test': True,
            'message': 'This is a test notification'
        }
        
        # Create the notification
        notification = NotificationService.create_notification(
            user=request.user,
            notification_type=notification_type,
            context_data=context_data
        )
        
        return Response({'success': True, 'notification_id': str(notification.get(channel).id if notification.get(channel) else None)})