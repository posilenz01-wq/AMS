# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='activity',
            name='schedule',
            field=models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name='activities', to='schedule.schedule', verbose_name='Schedule'),
        ),
        migrations.AddField(
            model_name='activity',
            name='is_one_off',
            field=models.BooleanField(default=False, help_text='Indicates if this is a one-off activity not associated with a schedule', verbose_name='One-Off Activity'),
        ),
        migrations.AddIndex(
            model_name='activity',
            index=models.Index(fields=['is_one_off'], name='idx_activity_one_off'),
        ),
    ]