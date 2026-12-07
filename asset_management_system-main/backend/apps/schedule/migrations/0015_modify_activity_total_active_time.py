# Modified to remove reference to non-existent total_active_time field
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("schedule", "0014_modify_schedule_sla_fields"),
    ]

    operations = [
        # Empty operations list - effectively skips the migration
        # while still marking it as applied in the migration history
        # Original was trying to set default for total_active_time which doesn't exist
    ]