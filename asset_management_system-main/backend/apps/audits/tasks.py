"""
Celery tasks for Audit Management.

This module provides scheduled tasks for audit management.
"""
import logging
import os
import tempfile

import humanize
from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.audits.services import AuditStatusService
from apps.audits.models import AuditRequest, AuditStatus

User = get_user_model()

logger = logging.getLogger(__name__)
    

@shared_task
def check_for_expired_audits():
    """
    Check for and handle expired audits.
    
    This task runs daily to check for audits that have passed their end date
    and are not in a completed or expired state.
    
    Returns:
        int: The number of audits that were marked as expired
    """

    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    try:
        # Iterate through all client organizations
        for client_org in ClientOrganization.objects.all():
            # Set up tenant database context
            setup_tenant_database(client_org)
            
            with tenant_context(client_org.id):
                
                logger.info(f"Checking for expired audits for client organization: {client_org.name}")

                # Check for expired audits
                with transaction.atomic():
                    count = AuditStatusService.check_for_expired_audits()
                    return count
                
    except Exception as e:
        # Log the error
        logger.error(f"Error checking for expired audits: {str(e)}", exc_info=True)
        return 0


@shared_task
def send_audit_reminders():
    """
    Send reminders for audits that are approaching their end date.
    
    This task runs daily to check for audits that are approaching their end date
    and sends reminders to the assigned auditors.
    
    Returns:
        int: The number of reminders sent
    """

    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    try:
        # Iterate through all client organizations
        for client_org in ClientOrganization.objects.all():
            # Set up tenant database context
            setup_tenant_database(client_org)

            with tenant_context(client_org.id):
        
                today = timezone.now().date()
                
                # Find audits that are ending in 3 days and are not completed or expired
                upcoming_audits = AuditRequest.objects.filter(
                    end_date=today + timezone.timedelta(days=3),
                    status__in=[AuditStatus.PENDING, AuditStatus.IN_PROGRESS, AuditStatus.PENDING_REVERIFIER]
                )
                
                count = 0
                for audit in upcoming_audits:
                    # Send reminder to assigned auditor
                    if audit.assigned_auditor:
                        # In a real implementation, this would send an email or notification
                        # For now, we'll just print a message
                        print(f"Reminder: Audit '{audit.name}' is ending in 3 days. Assigned to: {audit.assigned_auditor}")
                        count += 1
                        
                    # Send reminder to re-verifier if in PENDING_REVERIFIER state
                    if audit.status == AuditStatus.PENDING_REVERIFIER and audit.re_verifier:
                        # In a real implementation, this would send an email or notification
                        print(f"Reminder: Audit '{audit.name}' is ending in 3 days and needs re-verification. Re-verifier: {audit.re_verifier}")
                        count += 1
                        
                # return count
                
    except Exception as e:
        # Log the error
        print(f"Error sending audit reminders: {str(e)}")
        return 0


@shared_task(bind=True)
def audit_report_export_task(self, audit_request_id: str, user_id: str, company_id: str):
    """
    Generate and upload the two-sheet audit Excel report asynchronously.

    Flow: build workbook → write to temp file → upload to cloud →
    get signed URL (24h) → REPORT_DOWNLOAD notification.
    On failure: REPORT_GENERATION_FAILED notification.

    Parameters
    ----------
    audit_request_id : str   UUID of the AuditRequest to report on.
    user_id          : str   UUID of the user who triggered the download.
    company_id       : str   UUID of the ClientOrganization (tenant).
    """
    from apps.audits.summary import AuditSummaryService
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.notifications.models import NotificationType
    from apps.notifications.services import NotificationService
    from apps.reporting.services.report_export_service import ReportExportService

    try:
        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found: {company_id}")

        setup_tenant_database(client_org)

        with tenant_context(company_id):
            uploaded_by = User.objects.filter(id=user_id).first()

            try:
                # N+1 fix: eagerly load FK fields accessed in the workbook builder.
                audit_request = AuditRequest.objects.select_related(
                    'created_by', 'assigned_auditor', 're_verifier'
                ).get(id=audit_request_id)

                excel_bytes = AuditSummaryService.build_audit_excel_bytes(audit_request)

                safe_name = audit_request.name.replace(' ', '_').replace('/', '-')
                filename = f"audit_report_{safe_name}.xlsx"

                with tempfile.TemporaryDirectory() as temp_dir:
                    local_path = os.path.join(temp_dir, filename)
                    with open(local_path, 'wb') as f:
                        f.write(excel_bytes)
                    document = ReportExportService._upload_document(local_path, uploaded_by)

                public_sas_url = document.get_download_url(expire_seconds=1209600)

                notification_context = {
                    "user": {
                        "first_name": uploaded_by.first_name if uploaded_by else "User",
                        "username": uploaded_by.username if uploaded_by else "User",
                        "last_name": uploaded_by.last_name if uploaded_by else "",
                        "email": uploaded_by.email if uploaded_by else "-",
                    },
                    "report": {
                        "title": f"Audit Report — {audit_request.name}",
                        "report_type": "audit_report",
                        "generated_at": timezone.now().strftime("%Y-%m-%dT%H:%M:%S.%f"),
                        "file_size_display": humanize.naturalsize(document.file_size),
                        "download_url": public_sas_url,
                    },
                    "expiry_hours": 24,
                }
                NotificationService.create_notification(
                    uploaded_by, NotificationType.REPORT_DOWNLOAD, notification_context
                )

                return {"id": str(self.request.id), "status": "SUCCESS"}

            except Exception as inner_exc:
                logger.error(
                    "audit_report_export_task inner error for audit %s: %s",
                    audit_request_id, inner_exc, exc_info=True,
                )
                context_data = {
                    "user": {
                        "first_name": uploaded_by.first_name if uploaded_by else "User",
                        "username": uploaded_by.username if uploaded_by else "User",
                        "last_name": uploaded_by.last_name if uploaded_by else "",
                        "email": uploaded_by.email if uploaded_by else "-",
                    },
                    "report": {
                        "title": f"Audit Report — {audit_request_id}",
                        "report_type": "audit_report",
                        "requested_at": timezone.now().isoformat(),
                    },
                }
                NotificationService.create_notification(
                    uploaded_by, NotificationType.REPORT_GENERATION_FAILED, context_data
                )
                raise

    except Exception as exc:
        logger.error(
            "audit_report_export_task failed for audit %s: %s",
            audit_request_id, exc, exc_info=True,
        )
        return {"id": str(self.request.id), "status": "FAILURE", "error": str(exc)}