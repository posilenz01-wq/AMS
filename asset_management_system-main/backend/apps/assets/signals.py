"""
Signal handlers for the assets app.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


# ======================================
# Important: Asset signals
# ======================================

"""
Bulk Asset Creation via the bulk upload process does not trigger the pre_save and post_save signals for each asset created.
Nor trigger the save method. This is because the bulk_create method is used for performance reasons, which bypasses the individual save() calls for each instance.
This means that any logic that is normally executed in the pre_save or post_save signals will not be executed for each asset created in bulk.
Therefore, if there is critical logic in the pre_save or post_save signals that needs to be executed for each asset created in bulk, it should be moved to the serializer's create method or should be manually called within the _bulk_create_assets function after the bulk creation process.

"""