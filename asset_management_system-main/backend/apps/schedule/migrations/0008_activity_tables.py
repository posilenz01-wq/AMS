# Generated manually for activity tables
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('assets', '0001_initial'),
        ('master', '0001_initial'),
        ('users', '0001_initial'),
        ('schedule', '0007_alter_schedule_location'),
    ]

    operations = [
        migrations.CreateModel(
            name='Activity',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Activity ID')),
                ('generation_date', models.DateField(verbose_name='Generation Date')),
                ('due_date', models.DateField(verbose_name='Due Date')),
                ('start_date', models.DateTimeField(blank=True, null=True, verbose_name='Start Date')),
                ('pause_date', models.DateTimeField(blank=True, null=True, verbose_name='Pause Date')),
                ('resume_date', models.DateTimeField(blank=True, null=True, verbose_name='Resume Date')),
                ('completion_date', models.DateTimeField(blank=True, null=True, verbose_name='Completion Date')),
                ('status', models.CharField(choices=[('PENDING', 'Pending'), ('IN_PROGRESS', 'In Progress'), ('PAUSED', 'Paused'), ('COMPLETED', 'Completed'), ('CANCELLED', 'Cancelled')], default='PENDING', max_length=20, verbose_name='Status')),
                ('comments', models.TextField(blank=True, null=True, verbose_name='Comments')),
                ('time_taken', models.IntegerField(blank=True, null=True, verbose_name='Time Taken (minutes)')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('activity_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='activities', to='master.activitytype', verbose_name='Activity Type')),
                ('asset', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='activities', to='assets.asset', verbose_name='Asset')),
                ('assigned_user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assigned_activities', to='users.user', verbose_name='Assigned User')),
                ('checklist_template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activities', to='schedule.checklisttemplate', verbose_name='Checklist Template')),
                ('cost_template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activities', to='schedule.costtemplate', verbose_name='Cost Template')),
                ('location', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='activities', to='master.location', verbose_name='Location')),
                ('schedule', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='activities', to='schedule.schedule', verbose_name='Schedule')),
                ('user_group', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activities', to='schedule.usergroup', verbose_name='User Group')),
            ],
            options={
                'verbose_name': 'Activity',
                'verbose_name_plural': 'Activities',
                'ordering': ['-due_date'],
                'indexes': [
                    models.Index(fields=['schedule'], name='idx_activity_schedule'),
                    models.Index(fields=['asset'], name='idx_activity_asset'),
                    models.Index(fields=['user_group'], name='idx_activity_user_group'),
                    models.Index(fields=['assigned_user'], name='idx_activity_assigned_user'),
                    models.Index(fields=['status'], name='idx_activity_status'),
                    models.Index(fields=['due_date'], name='idx_activity_due_date'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ActivityCost',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Activity Cost ID')),
                ('label', models.CharField(max_length=100, verbose_name='Label')),
                ('value', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True, verbose_name='Value')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('activity', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='costs', to='schedule.activity', verbose_name='Activity')),
                ('cost_template_item', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activity_costs', to='schedule.costtemplateitem', verbose_name='Cost Template Item')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_activity_costs', to='users.user', verbose_name='Updated By')),
            ],
            options={
                'verbose_name': 'Activity Cost',
                'verbose_name_plural': 'Activity Costs',
                'ordering': ['activity', 'label'],
                'indexes': [
                    models.Index(fields=['activity'], name='idx_activity_cost_activity'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ActivityChecklist',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Activity Checklist ID')),
                ('label', models.CharField(max_length=255, verbose_name='Label')),
                ('is_completed', models.BooleanField(default=False, verbose_name='Completed')),
                ('completed_at', models.DateTimeField(blank=True, null=True, verbose_name='Completed At')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('activity', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='checklist_items', to='schedule.activity', verbose_name='Activity')),
                ('checklist_template_item', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activity_checklist_items', to='schedule.checklisttemplateitem', verbose_name='Checklist Template Item')),
                ('completed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='completed_checklist_items', to='users.user', verbose_name='Completed By')),
            ],
            options={
                'verbose_name': 'Activity Checklist Item',
                'verbose_name_plural': 'Activity Checklist Items',
                'ordering': ['activity', 'id'],
                'indexes': [
                    models.Index(fields=['activity'], name='idx_act_checklist_act'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ActivityAttachment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Attachment ID')),
                ('file_name', models.CharField(max_length=255, verbose_name='File Name')),
                ('file_size', models.IntegerField(verbose_name='File Size')),
                ('file_type', models.CharField(max_length=100, verbose_name='File Type')),
                ('file_path', models.CharField(max_length=500, verbose_name='File Path')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True, verbose_name='Uploaded At')),
                ('activity', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='schedule.activity', verbose_name='Activity')),
                ('uploaded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='uploaded_activity_attachments', to='users.user', verbose_name='Uploaded By')),
            ],
            options={
                'verbose_name': 'Activity Attachment',
                'verbose_name_plural': 'Activity Attachments',
                'ordering': ['-uploaded_at'],
                'indexes': [
                    models.Index(fields=['activity'], name='idx_act_attachment_act'),
                ],
            },
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Notification ID')),
                ('message', models.TextField(verbose_name='Message')),
                ('is_read', models.BooleanField(default=False, verbose_name='Read')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('activity', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to='schedule.activity', verbose_name='Activity')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='schedule_notifications', to='users.user', verbose_name='User')),
            ],
            options={
                'verbose_name': 'Notification',
                'verbose_name_plural': 'Notifications',
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['user'], name='idx_notification_user'),
                    models.Index(fields=['activity'], name='idx_notification_activity'),
                    models.Index(fields=['is_read'], name='idx_notification_read'),
                ],
            },
        ),
    ]