"""
Migration to update related_name fields in notification models.
"""

from django.db import migrations


def update_related_names(apps, schema_editor):
    """
    No-op function since we're only updating the Django model definitions,
    not the actual database schema.
    """
    pass


class Migration(migrations.Migration):
    """
    Migration to update related_name fields to avoid clashes with workflows app.
    This migration doesn't actually change the database schema, it just updates
    the Django model definitions to use different related_name values.
    """

    dependencies = [
        ('notifications', '0001_rename_notification_tables'),
    ]

    operations = [
        migrations.RunPython(
            update_related_names,
            reverse_code=migrations.RunPython.noop
        ),
    ]