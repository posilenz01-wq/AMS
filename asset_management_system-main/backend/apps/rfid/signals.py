"""
Signal handlers for RFID app.

This module defines signal handlers for automatically processing RFID transactions.
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings

from apps.multi_tenancy.tenant_context import get_current_tenant_id

from .models import RFIDTransaction

logger = logging.getLogger(__name__)
