"""
Celery configuration for Asset Management System.
"""

import os
import dotenv
import gc
import logging

from celery import Celery
from celery.signals import task_postrun

# Load environment variables from .env file
dotenv.load_dotenv()

# Set the default Django settings module
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "settings.development"
)

logger = logging.getLogger(__name__)

# Create the Celery app
app = Celery("asset_management")

# Use a string here to avoid namespace issues
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task to verify Celery is working."""
    logger.info(f"Request: {self.request!r}")


@task_postrun.connect
def cleanup_handler(sender=None, **kwargs):
    """Only cleanup app1 tasks"""
    if sender and hasattr(sender, 'app') and sender.app is app:
        logger.info(f"Cleaning up after task: {sender.name}")
        gc.collect()
