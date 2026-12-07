"""
Migration to rename notification tables from workflows to notifications app
and update related_name fields to avoid clashes.
"""

from django.db import migrations, models
from django.conf import settings


class Migration(migrations.Migration):
    """
    Migration to rename notification tables.
    """

    dependencies = [
        # This migration depends on the latest workflow migration
        ('notifications', '0002_update_related_names'),  # Update this to the actual latest migration
    ]

    operations = [
        # First rename the tables
        migrations.RunSQL(
            # Forward SQL: Rename tables
            sql="""
            ALTER TABLE notifications_notification RENAME TO workflows_notification;
            ALTER TABLE notifications_notificationpreference RENAME TO workflows_notificationpreference;
            ALTER TABLE notifications_notificationtemplate RENAME TO workflows_notificationtemplate;
            """,
            # Reverse SQL: Rename tables back
            reverse_sql="""
            ALTER TABLE workflows_notification RENAME TO notifications_notification;
            ALTER TABLE workflows_notificationpreference RENAME TO notifications_notificationpreference;
            ALTER TABLE workflows_notificationtemplate RENAME TO notifications_notificationtemplate;
            """
        ),
        
        # No need for an empty SQL statement
    ]