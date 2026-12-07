# Generated manually for schedule models
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('assets', '0002_initial'),
        ('master', '0002_initial'),
        ('schedule', '0004_add_checklist_template'),
    ]

    operations = [
        migrations.CreateModel(
            name='Schedule',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Schedule ID')),
                ('name', models.CharField(max_length=100, verbose_name='Name')),
                ('description', models.TextField(verbose_name='Description')),
                ('start_date', models.DateField(blank=True, null=True, verbose_name='Start Date')),
                ('frequency', models.IntegerField(blank=True, null=True, verbose_name='Frequency (days)')),
                ('end_date', models.DateField(blank=True, null=True, verbose_name='End Date')),
                ('execution_before', models.IntegerField(blank=True, help_text='Days before due date to start execution', null=True, verbose_name='Execution Before (days)')),
                ('reminder_before', models.IntegerField(blank=True, help_text='Days before due date to send reminder', null=True, verbose_name='Reminder Before (days)')),
                ('status', models.CharField(choices=[('DRAFT', 'Draft'), ('ACTIVE', 'Active'), ('COMPLETED', 'Completed'), ('CANCELLED', 'Cancelled')], default='DRAFT', max_length=20, verbose_name='Status')),
                ('is_active', models.BooleanField(default=False, verbose_name='Active')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('activity_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='schedules', to='master.activitytype', verbose_name='Activity Type')),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='schedules', to='assets.asset', verbose_name='Asset')),
                ('checklist_template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='schedules', to='schedule.checklisttemplate', verbose_name='Checklist Template')),
                ('cost_template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='schedules', to='schedule.costtemplate', verbose_name='Cost Template')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_schedules', to='users.user', verbose_name='Created By')),
                ('location', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='schedules', to='master.location', verbose_name='Location')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_schedules', to='users.user', verbose_name='Updated By')),
                ('user_group', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='schedules', to='schedule.usergroup', verbose_name='User Group')),
            ],
            options={
                'verbose_name': 'Schedule',
                'verbose_name_plural': 'Schedules',
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['name'], name='idx_schedule_name'),
                    models.Index(fields=['activity_type'], name='idx_schedule_activity_type'),
                    models.Index(fields=['asset'], name='idx_schedule_asset'),
                    models.Index(fields=['location'], name='idx_schedule_location'),
                    models.Index(fields=['user_group'], name='idx_schedule_user_group'),
                    models.Index(fields=['status'], name='idx_schedule_status'),
                    models.Index(fields=['is_active'], name='idx_schedule_active'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ScheduleAttachment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Attachment ID')),
                ('file_name', models.CharField(max_length=255, verbose_name='File Name')),
                ('file_size', models.IntegerField(verbose_name='File Size')),
                ('file_type', models.CharField(max_length=100, verbose_name='File Type')),
                ('file_path', models.CharField(max_length=500, verbose_name='File Path')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True, verbose_name='Uploaded At')),
                ('schedule', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='schedule.schedule', verbose_name='Schedule')),
                ('uploaded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='uploaded_schedule_attachments', to='users.user', verbose_name='Uploaded By')),
            ],
            options={
                'verbose_name': 'Schedule Attachment',
                'verbose_name_plural': 'Schedule Attachments',
                'ordering': ['-uploaded_at'],
                'indexes': [
                    models.Index(fields=['schedule'], name='idx_sched_attachment'),
                ],
            },
        ),
    ]