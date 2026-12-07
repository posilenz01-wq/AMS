# Generated manually

from django.db import migrations, models
import django.db.models.deletion
import uuid
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('schedule', '0008_activity_tables'),
    ]

    operations = [
        migrations.CreateModel(
            name='NotificationPreference',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Notification Preference ID')),
                ('notification_type', models.CharField(max_length=50, verbose_name='Notification Type')),
                ('email_enabled', models.BooleanField(default=True, verbose_name='Email Enabled')),
                ('push_enabled', models.BooleanField(default=True, verbose_name='Push Enabled')),
                ('in_app_enabled', models.BooleanField(default=True, verbose_name='In-App Enabled')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='schedule_notification_preferences', to=settings.AUTH_USER_MODEL, verbose_name='User')),
            ],
            options={
                'verbose_name': 'Notification Preference',
                'verbose_name_plural': 'Notification Preferences',
                'ordering': ['user', 'notification_type'],
                'unique_together': {('user', 'notification_type')},
            },
        ),
        migrations.AddIndex(
            model_name='notificationpreference',
            index=models.Index(fields=['user'], name='idx_notif_pref_user'),
        ),
        migrations.AddIndex(
            model_name='notificationpreference',
            index=models.Index(fields=['notification_type'], name='idx_notif_pref_type'),
        ),
    ]