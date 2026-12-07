"""RFID Reader table configuration."""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Reader = apps.get_model('rfid', 'Reader')

    ModelTableConfigGenerator.generate_and_register(
        model_class=Reader,
        name='rfid_reader',
        label='RFID Reader',
        # Floor-plan fields are intentionally excluded from Reader Master.
        exclude_fields={
            'config', 'floor_plan', 'detection_zone_polygon', 'location_mapping',
        },
        visible_by_default={
            'name', 'device_id', 'reader_type', 'location', 'last_seen', 'created_at',
        },
        column_patches={
            'location_detail.name': {'label': 'Location'},
            'description': {'visible': False},
            'scan_interval': {'label': 'Scan Interval (seconds)', 'visible': False},
            'debounce_time': {'label': 'Debounce Time (seconds)', 'visible': False},
            'threshold_time': {'label': 'Threshold Time (seconds)', 'visible': False},
            'updated_at': {'label': 'Updated At', 'visible': False},
            'created_by_detail.name': {'label': 'Created By', 'visible': False},
            'updated_by_detail.name': {'label': 'Updated By', 'visible': False},
        },
    )


_build()
