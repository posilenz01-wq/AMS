"""
URL patterns for the notifications app.
"""

from django.urls import path, include

urlpatterns = [
    # Include API URLs
    path('api/', include('apps.notifications.api.urls')),
]