# Generated manually

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('schedule', '0010_notification_updates'),
    ]

    operations = [
        # This migration is no longer needed since we updated the related_name in the initial migration
        # We'll keep it as a placeholder to maintain migration history
    ]