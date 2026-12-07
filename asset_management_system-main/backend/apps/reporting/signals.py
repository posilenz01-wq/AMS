"""
Signal handlers for the reporting app.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

# Import models when they are created
# from .models import Report