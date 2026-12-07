# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0009_notification_preferences'),
    ]

    operations = [
        migrations.AddField(
            model_name='notification',
            name='title',
            field=models.CharField(default='Notification', max_length=100, verbose_name='Title'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='notification',
            name='entity_type',
            field=models.CharField(default='Activity', max_length=50, verbose_name='Entity Type'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='notification',
            name='entity_id',
            field=models.UUIDField(blank=True, null=True, verbose_name='Entity ID'),
        ),
        migrations.AddField(
            model_name='notification',
            name='expires_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Expires At'),
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['entity_type', 'entity_id'], name='idx_notification_entity'),
        ),
    ]