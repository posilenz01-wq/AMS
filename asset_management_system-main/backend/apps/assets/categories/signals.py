"""
Signal handlers for the assets app.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

# Import models when they are created
# from .models import Asset, AssetMovement