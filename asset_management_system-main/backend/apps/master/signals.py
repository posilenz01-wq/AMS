"""
Signal handlers for the masters app.
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from apps.master.models import Location

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Location)
def update_location_hierarchy(sender, instance, created, **kwargs):
    """
    Signal handler to update the location hierarchy whenever a Location is created or updated.
    Skips if the save was only for the location_hierarchy field itself to prevent infinite recursion.
    """
    # Skip fixture loading
    if kwargs.get('raw'):
        return

    # If the save was triggered solely by a hierarchy update, do not recurse
    update_fields = kwargs.get('update_fields')
    if update_fields and set(update_fields) == {'location_hierarchy'}:
        return
    
    # Handle the Soft delete
    if hasattr(instance, 'is_deleted') and instance.is_deleted:
        return

    from apps.master.services import LocationService

    def _render():
        try:
            LocationService.render_location_hierarchy(instance.id)
        except Exception:
            logger.exception("Failed to render hierarchy for location %s", instance.id)

    transaction.on_commit(_render)
