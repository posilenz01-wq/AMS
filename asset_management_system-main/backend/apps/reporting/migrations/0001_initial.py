# Generated manually
import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='DashboardChartConfig',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('chart_type', models.CharField(help_text='Unique identifier for the chart type', max_length=50, unique=True, verbose_name='Chart Type')),
                ('display_name', models.CharField(help_text='User-friendly name for the chart', max_length=100, verbose_name='Display Name')),
                ('description', models.TextField(blank=True, help_text='Description of what the chart displays', null=True, verbose_name='Description')),
                ('required_permission', models.CharField(help_text='Permission required to view this chart', max_length=100, verbose_name='Required Permission')),
                ('default_visible', models.BooleanField(default=True, help_text='Whether the chart is visible by default', verbose_name='Default Visible')),
                ('chart_order', models.IntegerField(default=0, help_text='Order in which the chart appears', verbose_name='Chart Order')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_chart_configs', to='users.user')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_chart_configs', to='users.user')),
            ],
            options={
                'verbose_name': 'Dashboard Chart Configuration',
                'verbose_name_plural': 'Dashboard Chart Configurations',
                'ordering': ['chart_order', 'display_name'],
                'indexes': [models.Index(fields=['chart_type'], name='idx_chart_type'), models.Index(fields=['required_permission'], name='idx_chart_permission'), models.Index(fields=['default_visible'], name='idx_chart_visible')],
            },
        ),
        migrations.CreateModel(
            name='DashboardExport',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('export_format', models.CharField(choices=[('png', 'PNG'), ('jpg', 'JPG'), ('pdf', 'PDF'), ('csv', 'CSV'), ('excel', 'Excel')], max_length=10, verbose_name='Export Format')),
                ('chart_type', models.CharField(blank=True, help_text='Type of chart exported, null for full dashboard', max_length=50, null=True, verbose_name='Chart Type')),
                ('filters', models.JSONField(blank=True, help_text='Filters applied during export', null=True, verbose_name='Filters')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('file_path', models.CharField(blank=True, help_text='Path to the exported file', max_length=255, null=True, verbose_name='File Path')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='dashboard_exports', to='users.user', verbose_name='User')),
            ],
            options={
                'verbose_name': 'Dashboard Export',
                'verbose_name_plural': 'Dashboard Exports',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['user'], name='idx_export_user'), models.Index(fields=['export_format'], name='idx_export_format'), models.Index(fields=['chart_type'], name='idx_export_chart'), models.Index(fields=['created_at'], name='idx_export_date')],
            },
        ),
        migrations.CreateModel(
            name='UserDashboardPreferences',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('layout_type', models.CharField(choices=[('grid', 'Grid'), ('list', 'List')], default='grid', max_length=50, verbose_name='Layout Type')),
                ('visible_charts', models.JSONField(default=list, help_text='List of chart types that are visible to the user', verbose_name='Visible Charts')),
                ('refresh_interval', models.IntegerField(default=300, help_text='Auto-refresh interval in seconds', verbose_name='Refresh Interval')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='dashboard_preferences', to='users.user', verbose_name='User')),
            ],
            options={
                'verbose_name': 'User Dashboard Preference',
                'verbose_name_plural': 'User Dashboard Preferences',
                'ordering': ['user__email'],
                'indexes': [models.Index(fields=['user'], name='idx_dashboard_user')],
            },
        ),
    ]