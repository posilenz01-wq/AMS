# Generated manually

from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('company', '0001_initial'),
        ('schedule', '0003_cost_template'),
    ]

    operations = [
        migrations.CreateModel(
            name='ChecklistTemplate',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Checklist Template ID')),
                ('name', models.CharField(max_length=100, verbose_name='Name')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('company', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='checklist_templates', to='company.company', verbose_name='Company')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_checklist_templates', to='users.user', verbose_name='Created By')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_checklist_templates', to='users.user', verbose_name='Updated By')),
            ],
            options={
                'verbose_name': 'Checklist Template',
                'verbose_name_plural': 'Checklist Templates',
                'ordering': ['company', 'name'],
                'unique_together': {('company', 'name')},
                'indexes': [
                    models.Index(fields=['company'], name='idx_chkt_company'),
                    models.Index(fields=['name'], name='idx_chkt_name'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ChecklistTemplateItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Checklist Template Item ID')),
                ('question', models.CharField(max_length=255, verbose_name='Question')),
                ('display_order', models.IntegerField(verbose_name='Display Order')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('checklist_template', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='schedule.checklisttemplate', verbose_name='Checklist Template')),
            ],
            options={
                'verbose_name': 'Checklist Template Item',
                'verbose_name_plural': 'Checklist Template Items',
                'ordering': ['checklist_template', 'display_order'],
                'unique_together': {('checklist_template', 'question')},
                'indexes': [
                    models.Index(fields=['checklist_template'], name='idx_chkti_template'),
                ],
            },
        ),
    ]