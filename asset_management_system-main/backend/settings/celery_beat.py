"""
Celery beat schedule configuration for Asset Management System.
"""
from celery.schedules import crontab

# Celery beat schedule
CELERY_BEAT_SCHEDULE = {
    "generate-activities-daily": {
        "task": "apps.schedule.tasks.generate_activities_job",
        "schedule": crontab(hour=0, minute=0),  # Run at midnight every day
        "args": (),
    },
    "check-expired-schedules": {
        "task": "apps.schedule.tasks.check_expired_schedules_job",
        "schedule": crontab(hour=0, minute=30),  # Run at 12:30 AM every day
        "args": (),
    },
    "check-breached-activities": {
        "task": "apps.schedule.tasks.check_breached_activities_job",
        "schedule": crontab(hour=1, minute=30),  # Run at 1:30 AM every day
        "args": (),
    },
    "check-expired-audits": {
        "task": "apps.audits.tasks.check_for_expired_audits",
        "schedule": crontab(hour=1, minute=0),  # Run at 1 AM every day
        "args": (),
    },
    "send-audit-reminders": {
        "task": "apps.audits.tasks.send_audit_reminders",
        "schedule": crontab(hour=9, minute=0),  # Run at 9 AM every day
        "args": (),
    },
    "generate-depreciation-analytics-daily": {
        "task": "apps.assets.depreciations.tasks.generate_depreciation_analytics_dashboard_daily",
        "schedule": crontab(hour=0, minute=1),  # Run every 15 minutes
        "args": (),
    },
    'cleanup-orphaned-documents': {
        'task': 'apps.documents.tasks.periodic_orphaned_document_cleanup',
        'schedule': crontab(minute=0, hour='*/2'),  # Run every 2 hours
    },
    "process-pending-notifications": {
        "task": "apps.notifications.tasks.process_pending_notifications_job",
        "schedule": crontab(minute="*/30"),  # Safety-net sweep every 30 minutes
        "args": (),
    },
    "cleanup-warehouse-rfid-transactions-daily": {
        "task": "rfid.cleanup_warehouse_transactions_daily",
        "schedule": crontab(hour=2, minute=0),  # Run at 2 AM every day, dispatched in parallel per tenant
        "args": (),
    },
    "process-warehouse-rfid-scans": {
        "task": "rfid.process_warehouse_scans",
        "schedule": crontab(minute="*/5"),  # Every 5 minutes, dispatched in parallel per tenant
        "args": (),
    },
    "process-gate-rfid-scans": {
        "task": "rfid.process_gate_scans",
        # Safety-net sweep every 5 minutes, dispatched in parallel per tenant.
        # The primary, low-latency path is rfid.match_gate_scans_immediate,
        # dispatched straight from ingestion (apps/rfid/middleware/async_worker.py)
        # the moment an Entry/Exit scan is written - this sweep only catches
        # what that dispatch ever drops.
        "schedule": crontab(minute="*/5"),
        "args": (),
    },
}