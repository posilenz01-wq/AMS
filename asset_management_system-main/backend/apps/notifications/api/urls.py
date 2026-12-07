"""
URL patterns for the notifications API.
"""

from django.urls import path
from .views import (
    NotificationListView,
    NotificationUnreadListView,
    NotificationUnreadCountView,
    NotificationMarkReadView,
    NotificationMarkAllReadView,
    NotificationPreferenceViewSet,
    NotificationTestView,
)

_prefs = NotificationPreferenceViewSet

urlpatterns = [
    path('', NotificationListView.as_view(), name='notification-list'),
    path('unread/', NotificationUnreadListView.as_view(), name='notification-unread-list'),
    path('unread/count/', NotificationUnreadCountView.as_view(), name='notification-unread-count'),
    path('<uuid:pk>/read/', NotificationMarkReadView.as_view(), name='notification-mark-read'),
    path('read-all/', NotificationMarkAllReadView.as_view(), name='notification-mark-all-read'),
    path('test/', NotificationTestView.as_view(), name='notification-test'),

    # Preferences — global-status must precede <uuid:pk> to avoid UUID parse attempt
    path('preferences/',
         _prefs.as_view({'get': 'list'}),
         name='notification-preference-list'),
    path('preferences/global-status/',
         _prefs.as_view({'get': 'global_status', 'put': 'global_status'}),
         name='notification-preference-global-status'),
    path('preferences/<uuid:pk>/',
         _prefs.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'}),
         name='notification-preference-detail'),
    path('preferences/<uuid:pk>/channels/',
         _prefs.as_view({'patch': 'update_channels'}),
         name='notification-preference-channels'),
]