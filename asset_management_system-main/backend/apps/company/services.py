import calendar
import time
import re
from datetime import datetime

from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.utils.crypto import get_random_string
import string
from apps.company.models import AssetIDConfiguration

DEFAULT_CONFIG = {
        'use_category': True,
        'length_of_category': 3,
        'use_timestamp': True,
        'use_4_digit_year': False,
        'use_2_digit_year': False,
        'use_num_month': False,
        'use_char_month': False,
        'length_of_char_month': 3,
        'use_serial_no': False,
        'length_of_serial_no': 4,
        'total_length': 20
    }


def get_asset_id_config(company):
    """Retrieve a asset id config for a company by its ID."""
    return get_object_or_404(AssetIDConfiguration, company_id=company.id, is_active=True)

def generate_asset_id_by_company(asset):
    """Retrieve a asset id config"""
    # Default configuration
    
    config = AssetIDConfiguration.objects.filter(is_active=True).first()

    # If config is None, use default config
    if config is None:
        config = AssetIDConfiguration.objects.create(**DEFAULT_CONFIG)

    return generate_asset_id(config, asset, asset.asset_category)

def get_asset_id_config_by_id(id):
    """Retrieve a asset id config by its ID."""
    return get_object_or_404(AssetIDConfiguration, id=id, is_active=True)

def create_asset_id_config(data):
    """Create a asset id config for a company."""
    # data is a dict of validated fields
    return AssetIDConfiguration.objects.create(**data)

def update_asset_id_config(config, data):
    """Update an existing asset id config for a company."""
    for field, value in data.items():
        setattr(config, field, value)
    config.save()
    return config

def deactivate_asset_id_config(config):
    """Soft-delete (deactivate) asset id config for a company."""
    config.is_active = False
    config.save()
    return config

def get_or_create_asset_id_config():
    """Retrieve or create a default asset id config."""
    config = AssetIDConfiguration.objects.filter(is_active=True).first()

    # If config is None, use default config
    if config is None:
        config = AssetIDConfiguration.objects.create(**DEFAULT_CONFIG)
    return config

def generate_asset_id_forbu(config, **kwargs):

    # For each config attribute, use getattr with default values
    now = timezone.now()
    parts = []

    serial_number = kwargs.get('serial_number', None)
    asset_category = kwargs.get('asset_category', None)

    # Category
    if getattr(config, 'use_category', False) and asset_category:
        category_length = getattr(config, 'length_of_category', 3)
        category = re.sub(r'[^a-zA-Z0-9]', '', asset_category.name)[:category_length].upper()
        parts.append(category)

    # Timestamp
    if getattr(config, 'use_timestamp', True):
        timestamp = str(int(now.timestamp()))
        parts.append(timestamp)
    if getattr(config, 'use_4_digit_year', True):
        year = now.strftime('%Y')
    elif getattr(config, 'use_2_digit_year', False):
        year = now.strftime('%y')
    else:
        year = ''

    if getattr(config, 'use_num_month', True):
        month = now.strftime('%m')
    elif getattr(config, 'use_char_month', False):
        month = calendar.month_abbr[now.month][:getattr(config, 'length_of_char_month', 3)].upper()
    else:
        month = ''

    date_part = f"{year}{month}"
    if date_part:
        parts.append(date_part)

    # Add Random String
    code = get_random_string(6, allowed_chars=string.ascii_letters)
    parts.append(code.upper())

    # Serial Number
    if getattr(config, 'use_serial_no', True) and serial_number:
        serial_length = getattr(config, 'length_of_serial_no', 4)
        serial = re.sub(r'[^a-zA-Z0-9]', '', str(serial_number)).zfill(serial_length)
        parts.append(serial)

    asset_id = ''.join(parts)

    # Enforce total_length if set
    total_length = getattr(config, 'total_length', 20)
    if len(asset_id) > total_length:
        asset_id = asset_id[:total_length]

    return asset_id


def generate_asset_id(config, asset, asset_category=None):
    """
    Generate an asset ID based on the provided configuration.
    :param config: Configuration object or dict with user-defined factors
    :param asset: Asset instance
    :param category: Optional category name (if not using asset's category)
    :return: String asset ID
    """

    # For each config attribute, use getattr with default values
    now = timezone.now()
    parts = []

    # Category
    if getattr(config, 'use_category', False) and asset_category:
        category_length = getattr(config, 'length_of_category', 3)
        category = re.sub(r'[^a-zA-Z0-9]', '', asset_category.name)[:category_length].upper()
        parts.append(category)

    # Timestamp
    if getattr(config, 'use_timestamp', True):
        timestamp = str(int(now.timestamp()))
        parts.append(timestamp)
    if getattr(config, 'use_4_digit_year', True):
        year = now.strftime('%Y')
    elif getattr(config, 'use_2_digit_year', False):
        year = now.strftime('%y')
    else:
        year = ''

    if getattr(config, 'use_num_month', True):
        month = now.strftime('%m')
    elif getattr(config, 'use_char_month', False):
        month = calendar.month_abbr[now.month][:getattr(config, 'length_of_char_month', 3)].upper()
    else:
        month = ''

    date_part = f"{year}{month}"
    if date_part:
        parts.append(date_part)

    # Add Random String
    code = get_random_string(6, allowed_chars=string.ascii_letters)
    parts.append(code.upper())

    # Serial Number
    if getattr(config, 'use_serial_no', True) and hasattr(asset, 'serial_number'):
        serial_length = getattr(config, 'length_of_serial_no', 4)
        serial = re.sub(r'[^a-zA-Z0-9]', '', str(asset.serial_number)).zfill(serial_length)
        parts.append(serial)

    asset_id = ''.join(parts)

    # Enforce total_length if set
    total_length = getattr(config, 'total_length', 20)
    if len(asset_id) > total_length:
        asset_id = asset_id[:total_length]

    return asset_id

