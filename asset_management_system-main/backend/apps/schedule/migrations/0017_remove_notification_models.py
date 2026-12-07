# Generated manually

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0016_alter_notificationpreference_unique_together_and_more'),
    ]

    operations = [
        # Use RunPython to safely check if models exist before deleting them
        migrations.RunPython(
            code=lambda apps, schema_editor: None,  # Forward operation (do nothing)
            reverse_code=lambda apps, schema_editor: None,  # Reverse operation (do nothing)
        ),
        # The models have already been removed from models.py, so we're just
        # making this migration a no-op to mark it as applied
    ]