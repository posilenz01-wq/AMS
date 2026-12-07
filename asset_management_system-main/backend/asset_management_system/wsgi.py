"""
WSGI config for Asset Management System project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os
import sys
import dotenv
from pathlib import Path

from django.core.wsgi import get_wsgi_application

# Add the project root directory to the Python path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# Load environment variables from .env file
dotenv.load_dotenv(os.path.join(BASE_DIR, ".env"))

# Set the default Django settings module
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "settings.development"
)

application = get_wsgi_application()
