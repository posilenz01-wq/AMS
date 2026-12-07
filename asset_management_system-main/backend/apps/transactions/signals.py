from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

from .models import Transaction


@receiver(post_save, sender=Transaction)
def transaction_post_save(sender, instance, created, **kwargs):
    """
    Signal handler for post-save events on Transaction model.

    This can be used to implement business logic that should be executed
    after a transaction is created or updated.
    """
    if created:
        # Logic for newly created transactions
        pass
    else:
        # Logic for updated transactions
        if instance.status == Transaction.STATUS_COMPLETED:
            # Logic for completed transactions
            pass
        elif instance.status == Transaction.STATUS_CANCELLED:
            # Logic for cancelled transactions
            pass


@receiver(pre_delete, sender=Transaction)
def transaction_pre_delete(sender, instance, **kwargs):
    """
    Signal handler for pre-delete events on Transaction model.

    This can be used to implement business logic that should be executed
    before a transaction is deleted.
    """
    # Add any pre-delete logic here
    pass
