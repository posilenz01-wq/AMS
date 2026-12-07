# apps/core/urls.py

from django.urls import path
from apps.core.views import LiveHealthCheckView, ReadyHealthCheckView

urlpatterns = [
    path('live/', LiveHealthCheckView.as_view(), name='health-live'),
    path('ready/', ReadyHealthCheckView.as_view(), name='health-ready'),
]
