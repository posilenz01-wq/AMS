"""
WebSocket routing for RFID integration.
"""

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/rfid/reader/(?P<reader_id>\w+)/$', consumers.RFIDReaderConsumer.as_asgi()),
]
