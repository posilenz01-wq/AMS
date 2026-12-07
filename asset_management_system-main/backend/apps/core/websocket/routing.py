"""
WebSocket URL routing for the generic event consumer (ws/events/).
"""

from django.urls import re_path

from apps.core.websocket.consumers import EventConsumer

websocket_urlpatterns = [
    re_path(r"^ws/events/$", EventConsumer.as_asgi()),
]
