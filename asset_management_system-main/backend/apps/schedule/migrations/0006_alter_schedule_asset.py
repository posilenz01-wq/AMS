# Generated manually

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('assets', '0001_initial'),
        ('schedule', '0005_schedule_scheduleattachment'),
    ]

    operations = [
        migrations.AlterField(
            model_name='schedule',
            name='asset',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='schedules', to='assets.asset', verbose_name='Asset'),
        ),
    ]