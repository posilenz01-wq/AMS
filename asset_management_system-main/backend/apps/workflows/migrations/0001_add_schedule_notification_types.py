# Generated manually

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('workflows', '0001_initial'),
    ]

    operations = [
        # This migration doesn't need to modify the database schema
        # since the NotificationType is a TextChoices enum
        # and the notification_type field already exists.
        # The new choices will be available in the code.
    ]