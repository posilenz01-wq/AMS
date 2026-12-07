"""
Signal handlers for asset disposals.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

# Import models when needed
# from apps.assets.disposals.models import AssetDisposalRequest