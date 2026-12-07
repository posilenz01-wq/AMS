from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.company.models import Company, CompanyProfile
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Company)
def create_company_related_models(sender, instance, created, **kwargs):

    def create_related_models(company):
        CompanyProfile.objects.get_or_create(company=company)

        logger.info(f"Related models created for company: {company}")
        return True

    if created:
        # Use on_commit to ensure related models are only created if company save is committed
        transaction.on_commit(lambda: create_related_models(instance))
