# apps/permits/tasks.py

import logging

from celery import shared_task  # type: ignore[import]
from django.contrib.auth import get_user_model  # type: ignore[import]
from django.utils import timezone
import humanize

from apps.documents.serializers import DocumentSerializer
from apps.notifications.models import NotificationType
from apps.notifications.services import NotificationService
from apps.permits.models import Permit
from apps.permits.services import PermitService
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import tenant_context

User = get_user_model()

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def generate_permit_pdf_task(self, permit_id: str, user_id: str, company_id: str):

    user = None
    permit_details = None
    notification_context = None

    logger.info(
        "Task called with permit_id=%s user_id=%s company_id=%s",
        permit_id,
        user_id,
        company_id,
    )

    try:
        # 🔥 STEP 1: Load tenant first (BEFORE ANY ORM)
        client_org = ClientOrganization.objects.get(id=company_id)

        print(f"Setting up tenant database for company_id: {company_id}")
        print(f"Client Organization: {client_org.name} (ID: {client_org.id})")

        setup_tenant_database(client_org)

        print(f"Tenant database set up for company_id: {company_id}")

        # 🔥 STEP 2: HARD SET CONTEXT (IMPORTANT for router)
        with tenant_context(company_id):

            # NOW ORM is safe
            db_alias = f"tenant_{company_id}"

            permit_details = (Permit.objects.using(db_alias).filter(id=permit_id).first())
            
            print("permit_details =", permit_details)
            print("type =", type(permit_details))
            print(
                "permit_number =",
                permit_details.permit_number if permit_details else None
            )

            user = (User.objects.using(db_alias).filter(id=user_id).first())

            print("company_id =", company_id)

            print(
                "Permit by ID:",
                Permit.objects.filter(id=permit_id).values(
                    "id",
                    "permit_number",
                    "company_id"
                )
            )

            print(
                "Permit by ID+company:",
                Permit.objects.filter(
                    id=permit_id,
                    company_id=company_id
                ).values(
                    "id",
                    "permit_number",
                    "company_id"
                )
            )
            logger.info("DB used for Permit: %s", Permit.objects.db)
            logger.info("permit_id=%s permit_number=%s company_id=%s", permit_details.id if permit_details else "UNKNOWN", permit_details.permit_number if permit_details else "UNKNOWN", company_id)
            logger.info("exists=%s", Permit.objects.filter(id=permit_id).exists())

            if not permit_details or not user:
                raise ValueError("Permit or User not found")

            document = PermitService.generate_pdf(
                permit=permit_details,
                user=user,
            )

            public_sas_url = document.get_download_url(expire_seconds=1209600)
            document_data = DocumentSerializer(document).data
            document_data.update({"public_sas_url": public_sas_url})

            notification_context = {
                "user": {
                    "first_name": user.first_name if user else "User",
                    "username": user.username if user else "User",
                    "last_name": user.last_name if user else "",
                    "email": user.email if user else "-",
                },
                "document": {
                    "title": permit_details.permit_number if permit_details else "Unknown Permit",
                    "permit_type": permit_details.permit_type if permit_details else "Unknown Type",
                    "generated_at": timezone.now().strftime("%Y-%m-%dT%H:%M:%S.%f"),
                    "file_size_display": humanize.naturalsize(document.file_size),
                    "download_url": public_sas_url,
                },
                "expiry_hours": 24,
            }

            NotificationService.create_notification(
                user=user,
                notification_type=NotificationType.DOCUMENT_DOWNLOAD,
                context_data=notification_context,
            )

            return {
                "status": "SUCCESS",
                "document_id": str(document.id),
            }

    except Exception as exc:
        logger.exception("Failed to generate PDF for permit %s", permit_id)

        notification_context = {
            "user": {
                "first_name": user.first_name if user else "User",
                "username": user.username if user else "User",
                "last_name": user.last_name if user else "",
                "email": user.email if user else "-",
            },
            "document": {
                "title": permit_details.permit_number if permit_details else "Unknown Permit",
                "permit_type": permit_details.permit_type if permit_details else "Unknown Type",
                "requested_at": timezone.now().isoformat(),
            },
        }

        # 🔥 SAFE GUARD (IMPORTANT FIX)
        if user is not None:
            NotificationService.create_notification(
                user=user,
                notification_type=NotificationType.REPORT_GENERATION_FAILED,
                context_data=notification_context,
            )

        return {
            "status": "FAILURE",
            "error": str(exc),
        }