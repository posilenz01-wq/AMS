# Generated manually for depreciation parameters
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('assets', '0007_delete_assetdisposalrequest'),
    ]

    operations = [
        migrations.AddField(
            model_name='asset',
            name='depreciation_rate',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=5,
                null=True,
                verbose_name='Depreciation Rate (%)'
            ),
        ),
        migrations.AddField(
            model_name='asset',
            name='depreciation_start_date',
            field=models.DateField(
                blank=True,
                null=True,
                verbose_name='Depreciation Start Date'
            ),
        ),
        migrations.AddField(
            model_name='asset',
            name='expected_end_date',
            field=models.DateField(
                blank=True,
                null=True,
                verbose_name='Expected End Date'
            ),
        ),
        migrations.AddField(
            model_name='asset',
            name='residual_value',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=15,
                null=True,
                verbose_name='Residual Value'
            ),
        ),
        migrations.AddField(
            model_name='asset',
            name='accumulated_depreciation_opening_balance',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=15,
                null=True,
                verbose_name='Accumulated Depreciation Opening Balance'
            ),
        ),
    ]