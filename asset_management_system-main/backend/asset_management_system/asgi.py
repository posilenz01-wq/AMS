"""
ASGI config for Asset Management System project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/asgi/
"""

import os
import dotenv

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

# Load environment variables from .env file
dotenv.load_dotenv()

# Set the default Django settings module
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "settings.development"
)

# Initialize Django ASGI application
django_asgi_app = get_asgi_application()

# Import websocket routing after Django is initialized
from apps.rfid.routing import websocket_urlpatterns as rfid_ws_urlpatterns
from apps.core.websocket.routing import websocket_urlpatterns as event_ws_urlpatterns
from apps.core.middleware.ws_auth import JWTWebSocketAuthMiddleware

# One router, one auth middleware, one endpoint (ws/events/) for every
# real-time push this app delivers, web or mobile alike — the connection's
# credential (token/access_token vs app_token, see apps.core.middleware.ws_auth) is what
# tells web and mobile apart, not a separate URL. Device registration is a
# plain REST resource (apps.users.views.DeviceRegistrationView), not a
# socket — a single request/response has no business being a long-lived
# connection. AuthMiddlewareStack (session/cookie) is kept underneath for
# backward compatibility with the RFID reader flow, which historically didn't
# carry a JWT.
all_ws_urlpatterns = (
    rfid_ws_urlpatterns
    + event_ws_urlpatterns
)

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": JWTWebSocketAuthMiddleware(
            AuthMiddlewareStack(
                URLRouter(all_ws_urlpatterns)
            )
        ),
    }
)
