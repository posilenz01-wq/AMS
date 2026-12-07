
import os
import django
import logging
import sys

# Load environment variables from .env file at the project root
from dotenv import load_dotenv
from pathlib import Path


# Set up Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Explicitly load environment variables from .env file
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "settings.development"
)
django.setup()

# ===================  Celery Import ========================
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings.development')

app = Celery('ams')
app.config_from_object('django.conf:settings', namespace='CELERY')

from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.services.auditlog import AuditLogService

def main():

    org = ClientOrganization.objects.filter(is_active=True).first()
    if not org:
        print("No active ClientOrganization found.")
        return

    AuditLogService.log_client_organization_created(org)

if __name__ == "__main__":
    main()