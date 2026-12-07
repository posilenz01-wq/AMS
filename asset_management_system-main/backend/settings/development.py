"""
Development settings for Asset Management System project.
"""

from datetime import timedelta
from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

# CORS settings for development
CORS_ALLOW_ALL_ORIGINS = True

# Email backend for development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Disable password validation for development
AUTH_PASSWORD_VALIDATORS = []

# Set Django Debug Toolbar
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
INTERNAL_IPS = [
    "172.18.0.7",  # Docker internal IP
    "127.0.0.1",
]
INTERNAL_IPS.extend([x for x in ALLOWED_HOSTS if x])

# Debug Toolbar Settings
def show_toolbar(request):
    return True  # Always show toolbar for testing

DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": show_toolbar,
}

# Simplified JWT settings for development
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': False,
}

# Logging
# Use the human-readable "verbose" formatter for console stdout in development
# instead of the structured JSON format (which is meant for Promtail/Loki in prod).
# Override with LOG_FORMAT=json if you need to test structured output locally.
if os.environ.get("LOG_FORMAT") != "json":
    LOGGING["handlers"]["console"]["formatter"] = "verbose"
# LOGGING['loggers']['django']['level'] = 'DEBUG'
