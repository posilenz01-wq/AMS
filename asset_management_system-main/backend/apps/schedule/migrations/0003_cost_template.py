"""
Migration for cost template models.
"""
import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('company', '0001_initial'),
        ('users', '0001_initial'),
        ('schedule', '0002_usergroup_is_active'),
    ]

    operations = [
        migrations.CreateModel(
            name='CostTemplate',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Cost Template ID')),
                ('name', models.CharField(max_length=100, verbose_name='Name')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('company', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cost_templates', to='company.company', verbose_name='Company')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_cost_templates', to='users.user', verbose_name='Created By')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_cost_templates', to='users.user', verbose_name='Updated By')),
            ],
            options={
                'verbose_name': 'Cost Template',
                'verbose_name_plural': 'Cost Templates',
                'ordering': ['company', 'name'],
                'unique_together': {('company', 'name')},
                'indexes': [
                    models.Index(fields=['company'], name='idx_ct_company'),
                    models.Index(fields=['name'], name='idx_ct_name'),
                ],
            },
        ),
        migrations.CreateModel(
            name='CostTemplateItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False, verbose_name='Cost Template Item ID')),
                ('label', models.CharField(max_length=100, verbose_name='Label')),
                ('is_mandatory', models.BooleanField(default=False, verbose_name='Mandatory')),
                ('display_order', models.IntegerField(verbose_name='Display Order')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('cost_template', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='schedule.costtemplate', verbose_name='Cost Template')),
            ],
            options={
                'verbose_name': 'Cost Template Item',
                'verbose_name_plural': 'Cost Template Items',
                'ordering': ['cost_template', 'display_order'],
                'unique_together': {('cost_template', 'label')},
                'indexes': [
                    models.Index(fields=['cost_template'], name='idx_cti_template'),
                ],
            },
        ),
    ]