from django.db import migrations

class Migration(migrations.Migration):
    """
    This migration replaces the original SLA fields modification.
    The original migration was trying to reference 'sla_business_hours_only' column
    which doesn't exist in the schedule_schedule table.
    """

    dependencies = [
        ('schedule', '0013_activity_task_id_activity_total_paused_duration_and_more'),
    ]

    operations = [
        # Empty operations list - effectively skips the migration
        # while still marking it as applied in the migration history
    ]