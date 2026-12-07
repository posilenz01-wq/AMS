
# Custom Forms Setup and Configuration Guide

## Overview

This guide provides comprehensive instructions for setting up and configuring the Custom Forms feature in the Asset Management System. It covers installation, configuration, database setup, and initial data seeding.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Database Configuration](#database-configuration)
4. [Django Settings](#django-settings)
5. [URL Configuration](#url-configuration)
6. [Initial Data Setup](#initial-data-setup)
7. [Environment Configuration](#environment-configuration)
8. [Testing Setup](#testing-setup)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

- Python 3.8+
- Django 4.2+
- PostgreSQL 12+ (recommended) or MySQL 8.0+
- Redis (for caching and Celery)

### Required Python Packages

```bash
# Core dependencies
pip install django>=4.2
pip install djangorestframework>=3.14
pip install django-filter>=22.1
pip install psycopg2-binary>=2.9  # For PostgreSQL
pip install redis>=4.0
pip install celery>=5.2

# Optional but recommended
pip install django-cors-headers>=3.13
pip install django-extensions>=3.2
pip install django-debug-toolbar>=3.2
```

### Database Requirements

The Custom Forms feature requires:
- UUID support (native in PostgreSQL, available in MySQL 8.0+)
- JSON field support
- Foreign key constraints
- Unique constraints

## Installation

### Step 1: Add to Django Apps

Update your Django settings to include the custom forms app:

```python
# settings/base.py
INSTALLED_APPS = [
    # Django core apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third-party apps
    'rest_framework',
    'django_filters',
    'corsheaders',
    
    # Project apps
    'apps.core',
    'apps.company',
    'apps.users',
    'apps.assets',
    'apps.audits',
    'apps.custom_forms',  # Add this line
    
    # Other apps...
]

# Tenant-specific apps (for multi-tenancy)
TENANT_SPECIFIC_APPS = [
    'apps.custom_forms',
    'apps.assets',
    'apps.audits',
    # Other tenant-specific apps...
]
```

### Step 2: Configure Database Settings

```python
# settings/base.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'asset_management'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', ''),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# Enable UUID extension for PostgreSQL
if 'postgresql' in DATABASES['default']['ENGINE']:
    DATABASES['default']['OPTIONS']['init_command'] = (
        "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";"
    )
```

### Step 3: Configure REST Framework

```python
# settings/base.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.OrderingFilter',
        'rest_framework.filters.SearchFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'apps.core.pagination.StandardResultsSetPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.MultiPartParser',
        'rest_framework.parsers.FormParser',
    ],
}
```

## Database Configuration

### Step 1: Run Migrations

```bash
# Create and apply custom forms migrations
python manage.py makemigrations custom_forms
python manage.py migrate custom_forms

# If you have existing target models, create migrations for them
python manage.py makemigrations assets
python manage.py migrate assets

python manage.py makemigrations audits
python manage.py migrate audits
```

### Step 2: Verify Database Schema

Check that the following tables were created:

```sql
-- Custom forms tables
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name LIKE 'custom_forms_%';

-- Expected tables:
-- custom_forms_listmaster
-- custom_forms_listmasteroption
-- custom_forms_customsection
-- custom_forms_customfielddefinition
-- custom_forms_systemfieldvisibility
```

### Step 3: Create Database Indexes (Optional)

For better performance, create additional indexes:

```sql
-- Indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_custom_forms_section_content_type 
ON custom_forms_customsection(content_type_id, company_id);

CREATE INDEX IF NOT EXISTS idx_custom_forms_field_section 
ON custom_forms_customfielddefinition(section_id, order);

CREATE INDEX IF NOT EXISTS idx_custom_forms_field_content_type 
ON custom_forms_customfielddefinition(content_type_id, company_id);

CREATE INDEX IF NOT EXISTS idx_custom_forms_option_list_master 
ON custom_forms_listmasteroption(list_master_id, order);

CREATE INDEX IF NOT EXISTS idx_custom_forms_system_field_visibility 
ON custom_forms_systemfieldvisibility(content_type_id, company_id);
```

## Django Settings

### Complete Settings Configuration

```python
# settings/base.py
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Custom Forms Configuration
CUSTOM_FORMS_CONFIG = {
    'ENABLE_CACHING': True,
    'CACHE_TIMEOUT': 300,  # 5 minutes
    'MAX_FIELD_LENGTH': 500,
    'MAX_VALIDATION_RULES_SIZE': 1024,  # bytes
    'ALLOWED_FIELD_TYPES': [
        'textbox',
        'multiline_text',
        'numeric',
        'decimal',
        'choices',
        'multi_choices',
        'date',
        'email',
    ],
    'ALLOWED_RENDER_TYPES': [
        'single_select',
        'radio_button',
        'multi_select',
        'checkboxes',
    ],
}

# Caching Configuration
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://localhost:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'ams_custom_forms',
        'TIMEOUT': 300,
    }
}

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'logs/custom_forms.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'apps.custom_forms': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}

# Celery Configuration (for async tasks)
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
```

### Environment-Specific Settings

#### Development Settings

```python
# settings/development.py
from .base import *

DEBUG = True

# Additional development-specific settings
CUSTOM_FORMS_CONFIG.update({
    'ENABLE_DEBUG_LOGGING': True,
    'VALIDATE_SCHEMA_STRICTLY': True,
})

# Enable Django Debug Toolbar
if DEBUG:
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
    
    INTERNAL_IPS = ['127.0.0.1', '::1']
    
    DEBUG_TOOLBAR_CONFIG = {
        'SHOW_TOOLBAR_CALLBACK': lambda request: DEBUG,
    }
```

#### Production Settings

```python
# settings/production.py
from .base import *

DEBUG = False

# Security settings
SECURE_SSL_REDIRECT = False  # Ingress handles TLS termination — never redirect in Django
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Custom Forms production settings
CUSTOM_FORMS_CONFIG.update({
    'ENABLE_CACHING': True,
    'CACHE_TIMEOUT': 600,  # 10 minutes in production
    'ENABLE_DEBUG_LOGGING': False,
})

# Production logging
LOGGING['handlers']['file']['filename'] = '/var/log/ams/custom_forms.log'
LOGGING['loggers']['apps.custom_forms']['level'] = 'WARNING'
```

## URL Configuration

### Main URL Configuration

```python
# asset_management_system/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

API_V1_PREFIX = "api/v1"

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),
    
    # API v1 endpoints
    path(f"{API_V1_PREFIX}/", include("apps.core.core_urls")),
    path(f"{API_V1_PREFIX}/assets/", include("apps.assets.urls")),
    path(f"{API_V1_PREFIX}/audits/", include("apps.audits.urls")),
    
    # Custom Forms endpoints
    path(f"{API_V1_PREFIX}/custom-forms/", include("apps.custom_forms.urls")),
    
    # Health check
    path("health/", include("apps.core.urls")),
]

# Serve static files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

### Custom Forms URL Configuration

The URLs are already configured in [`apps/custom_forms/urls.py`](../../backend/apps/custom_forms/urls.py). Verify the configuration:

```python
# apps/custom_forms/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.custom_forms.views import (
    CustomSectionViewSet,
    CustomFieldDefinitionViewSet,
    SystemFieldVisibilityViewSet,
    ListMasterViewSet,
    ListMasterOptionViewSet,
    CustomFormEntityOptionsView,
    CustomFormMenuView,
)

router = DefaultRouter()
router.register(r"sections", CustomSectionViewSet, basename="custom_forms_section")
router.register(r"system-fields", SystemFieldVisibilityViewSet, basename="custom_forms_system_field")
router.register(r"list-masters", ListMasterViewSet, basename="custom_forms_list_master")

urlpatterns = [
    path("", include(router.urls)),
    path("entity-options/", CustomFormEntityOptionsView.as_view(), name="custom_forms_entity-options"),
    path("menu/", CustomFormMenuView.as_view(), name="custom_forms_menu"),
    
    # Nested routes
    path("sections/<uuid:section_pk>/fields/", CustomFieldDefinitionViewSet.as_view({"get": "list", "post": "create"})),
    path("sections/<uuid:section_pk>/fields/<uuid:pk>/", CustomFieldDefinitionViewSet.as_view({"get": "retrieve", "patch": "partial_update", "delete": "destroy"})),
    
    path("list-masters/<uuid:list_master_pk>/options/", ListMasterOptionViewSet.as_view({"get": "list", "post": "create"})),
    path("list-masters/<uuid:list_master_pk>/options/<uuid:pk>/", ListMasterOptionViewSet.as_view({"get": "retrieve", "patch": "partial_update", "delete": "destroy"})),
    path("list-masters/<uuid:list_master_pk>/options/reorder/", ListMasterOptionViewSet.as_view({"post": "reorder"})),
]
```

## Initial Data Setup

### Step 1: Create Management Command

Create a management command to set up initial data:

```python
# apps/custom_forms/management/commands/setup_custom_forms.py
from django.core.management.base import BaseCommand
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import SystemFieldVisibility
from apps.assets.models import Asset
from apps.audits.models import AuditRequest

class Command(BaseCommand):
    help = 'Set up initial custom forms data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--company-id',
            type=str,
            help='Company ID to set up data for (optional)',
        )

    def handle(self, *args, **options):
        company_id = options.get('company_id')
        
        self.stdout.write('Setting up custom forms initial data...')
        
        # Set up system field visibility for Asset model
        self.setup_asset_system_fields(company_id)
        
        # Set up system field visibility for AuditRequest model
        self.setup_audit_system_fields(company_id)
        
        self.stdout.write(
            self.style.SUCCESS('Successfully set up custom forms initial data')
        )

    def setup_asset_system_fields(self, company_id=None):
        """Set up system field visibility for Asset model"""
        content_type = ContentType.objects.get_for_model(Asset)
        
        # Define system fields that can be configured
        system_fields = [
            {'slug': 'description', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'serial_number', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'model_number', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'manufacturer', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'purchase_date', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'warranty_expiry', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'notes', 'is_hidden': True, 'is_mandatory': False},
        ]
        
        for field_config in system_fields:
            SystemFieldVisibility.objects.get_or_create(
                content_type=content_type,
                slug=field_config['slug'],
                company_id=company_id,
                defaults={
                    'is_hidden': field_config['is_hidden'],
                    'is_mandatory': field_config['is_mandatory'],
                }
            )
        
        self.stdout.write(f'Set up {len(system_fields)} system fields for Asset model')

    def setup_audit_system_fields(self, company_id=None):
        """Set up system field visibility for AuditRequest model"""
        content_type = ContentType.objects.get_for_model(AuditRequest)
        
        system_fields = [
            {'slug': 'audit_type', 'is_hidden': False, 'is_mandatory': True},
            {'slug': 'scheduled_date', 'is_hidden': False, 'is_mandatory': True},
            {'slug': 'notes', 'is_hidden': False, 'is_mandatory': False},
            {'slug': 'priority', 'is_hidden': True, 'is_mandatory': False},
        ]
        
        for field_config in system_fields:
            SystemFieldVisibility.objects.get_or_create(
                content_type=content_type,
                slug=field_config['slug'],
                company_id=company_id,
                defaults={
                    'is_hidden': field_config['is_hidden'],
                    'is_mandatory': field_config['is_mandatory'],
                }
            )
        
        self.stdout.write(f'Set up {len(system_fields)} system fields for AuditRequest model')
```

### Step 2: Create Sample Data Command

```python
# apps/custom_forms/management/commands/create_sample_custom_forms.py
from django.core.management.base import BaseCommand
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import (
    ListMaster, ListMasterOption, CustomSection, CustomFieldDefinition
)
from apps.assets.models import Asset

class Command(BaseCommand):
    help = 'Create sample custom forms data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample custom forms data...')
        
        # Create sample list masters
        condition_list = self.create_condition_list_master()
        priority_list = self.create_priority_list_master()
        
        # Create sample custom section for assets
        self.create_asset_custom_section(condition_list, priority_list)
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample custom forms data')
        )

    def create_condition_list_master(self):
        """Create a list master for asset conditions"""
        list_master, created = ListMaster.objects.get_or_create(
            name="Asset Conditions",
            defaults={
                'description': "Physical condition ratings for assets"
            }
        )
        
        if created:
            conditions = [
                ('Excellent', 0),
                ('Good', 1),
                ('Fair', 2),
                ('Poor', 3),
                ('Needs Repair', 4),
            ]
            
            for label, order in conditions:
                ListMasterOption.objects.create(
                    list_master=list_master,
                    label=label,
                    order=order
                )
            
            self.stdout.write(f'Created condition list master with {len(conditions)} options')
        
        return list_master

    def create_priority_list_master(self):
        """Create a list master for priorities"""
        list_master, created = ListMaster.objects.get_or_create(
            name="Priority Levels",
            defaults={
                'description': "Priority levels for various operations"
            }
        )
        
        if created:
            priorities = [
                ('Low', 0),
                ('Medium', 1),
                ('High', 2),
                ('Critical', 3),
            ]
            
            for label, order in priorities:
                ListMasterOption.objects.create(
                    list_master=list_master,
                    label=label,
                    order=order
                )
            
            self.stdout.write(f'Created priority list master with {len(priorities)} options')
        
        return list_master

    def create_asset_custom_section(self, condition_list, priority_list):
        """Create a sample custom section for assets"""
        content_type = ContentType.objects.get_for_model(Asset)
        
        section, created = CustomSection.objects.get_or_create(
            content_type=content_type,
            name="Acquisition & Maintenance",
            defaults={'order': 0}
        )
        
        if created:
            # Create sample custom fields
            fields = [
                {
                    'slug': 'purchase_order_number',
                    'field_type': 'textbox',
                    'label': 'Purchase Order Number',
                    'hint_text': 'Enter the PO number for this asset',
                    'is_mandatory': False,
                    'order': 0,
                    'validation_rules': {'max_length': 50}
                },
                {
                    'slug': 'vendor_contact',
                    'field_type': 'email',
                    'label': 'Vendor Contact Email',
                    'hint_text': 'Primary contact email for the vendor',
                    'is_mandatory': False,
                    'order': 1,
                    'validation_rules': {'max_length': 255}
                },
                {
                    'slug': 'warranty_period_months',
                    'field_type': 'numeric',
                    'label': 'Warranty Period (Months)',
                    'hint_text': 'Warranty period in months',
                    'is_mandatory': False,
                    'order': 2,
                    'validation_rules': {'min_value': '0', 'max_value': '120'}
                },
                {
                    'slug': 'installation_date',
                    'field_type': 'date',
                    'label': 'Installation Date',
                    'hint_text': 'When was this asset installed?',
                    'is_mandatory': False,
                    'order': 3,
                    'validation_rules': {
                        'allow_future_date': True,
                        'allow_past_date': True,
                        'default_to_today': False
                    }
                },
                {
                    'slug': 'physical_condition',
                    'field_type': 'choices',
                    'label': 'Physical Condition',
                    'hint_text': 'Current physical condition of the asset',
                    'is_mandatory': False,
                    'order': 4,
                    'render_type': 'single_select',
                    'list_master': condition_list
                },
                {
                    'slug': 'maintenance_notes',
                    'field_type': 'multiline_text',
                    'label': 'Maintenance Notes',
                    'hint_text': 'Additional maintenance information',
                    'is_mandatory': False,
                    'order': 5,
                    'validation_rules': {'max_length': 1000}
                }
            ]
            
            for field_config in fields:
                CustomFieldDefinition.objects.create(
                    section=section,
                    **field_config
                )
            
            self.stdout.write(f'Created custom section with {len(fields)} fields')
```

### Step 3: Run Setup Commands

```bash
# Set up initial system field visibility
python manage.py setup_custom_forms

# Create sample data (optional, for testing)
python manage.py create_sample_custom_forms
```

## Environment Configuration

### Environment Variables

Create a `.env` file for environment-specific configuration:

```bash
# .env
# Database Configuration
DB_NAME=asset_management
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432

# Redis Configuration
REDIS_URL=redis://localhost:6379/1

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Custom Forms Configuration
CUSTOM_FORMS_CACHE_TIMEOUT=300
CUSTOM_FORMS_MAX_FIELD_LENGTH=500
CUSTOM_FORMS_ENABLE_DEBUG=true

# Security
SECRET_KEY=your-secret-key-here
DEBUG=true
ALLOWED_HOSTS=localhost,127.0.0.1

# Logging
LOG_LEVEL=INFO
LOG_FILE_PATH=logs/custom_forms.log
```

### Docker Configuration

If using Docker, create a `docker-compose.yml` for development:

```yaml
# docker-compose.yml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_DB: asset_management
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"

  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    volumes:
      - .:/code
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
    environment:
      - DEBUG=1
      - DB_HOST=db
      - REDIS_URL=redis://redis:6379/1

  celery:
    build: .
    command: celery -A asset_management_system worker -l info
    volumes:
      - .:/code
    depends_on:
      - db
      - redis
    environment:
      - DEBUG=1
      - DB_HOST=db
      - CELERY_BROKER_URL=redis://redis:6379/0

volumes:
  postgres_data:
```

## Testing Setup

### Test Database Configuration

```python
# settings/test.py
from .base import *

# Use in-memory SQLite for faster tests
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Disable caching in tests
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
    }
}

# Disable Celery in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Custom forms test configuration
CUSTOM_FORMS_CONFIG.update({
    'ENABLE_CACHING': False,
    'VALIDATE_SCHEMA_STRICTLY': True,
    'ENABLE_DEBUG_LOGGING': True,
})
```

### Test Data Fixtures

Create test fixtures for consistent testing:

```python
# apps/custom_forms/fixtures/test_data.py
import pytest
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import (
    ListMaster, ListMasterOption, CustomSection, CustomFieldDefinition
)
from apps.assets.models import Asset

@pytest.fixture
def asset_content_type():
    return ContentType.objects.get_for_model(Asset)

@pytest.fixture
def sample_list_master():
    list_master = ListMaster.objects.create(
        name="Test Conditions",
        description="Test condition list"
    )
    
    options = ['Excellent', 'Good', 'Fair', 'Poor']
    for i, label in enumerate(options):
        ListMasterOption.objects.create(
            list_master=list_master,
            label=label,
            order=i
        )
    
    return list_master

@pytest.fixture
def sample_custom_section(asset_content_type):
    return CustomSection.objects.create(
        content_type=asset_content_type,
        name="Test Section",
        order=0
    )

@pytest.fixture
def sample_text_field(sample_custom_section):
    return CustomFieldDefinition.objects.create(
        section=sample_custom_section,
        slug="test_text",
        field_type="textbox",
        label="Test Text Field",
        is_mandatory=False,
        validation_rules={"max_length": 100}
    )
```

## Production Deployment

### Step 1: Production Settings

```python
# settings/production.py
from .base import *
import os

DEBUG = False
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')

# Database with connection pooling
DATABASES['default'].update({
    'CONN_MAX_AGE': 60,
    'OPTIONS': {
        'MAX_CONNS': 20,
        'MIN_CONNS': 5,
    }
})

# Production caching with Redis Cluster
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': [
            os.getenv('REDIS_PRIMARY_URL'),
            os.getenv('REDIS_REPLICA_URL'),
        ],
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.ShardClient',
            'CONNECTION_POOL_KWARGS': {
                'max_connections': 50,
                'retry_on_timeout': True,
            },
        },
    }
}

# Production logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            'format': '{"time": "%(asctime)s", "level": "%(levelname)s", "module": "%(module)s", "message": "%(message)s"}',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/ams/custom_forms.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'json',
        },
    },
    'loggers': {
        'apps.custom_forms': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
```

### Step 2: Deployment Script

```bash
#!/bin/bash
# deploy.sh

set -e

echo "Starting Custom Forms deployment..."

# Backup database
echo "Creating database backup..."
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql

# Pull latest code
echo "Pulling latest code..."
git pull origin main

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Run migrations
echo "Running migrations..."
python manage.py migrate custom_forms
python manage.py migrate

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Clear cache
echo "Clearing cache..."
python manage.py shell -c "from django.core.cache import cache; cache.clear()"

# Restart services
echo "Restarting services..."
sudo systemctl restart gunicorn
sudo systemctl restart celery
sudo systemctl restart nginx

echo "Deployment completed successfully!"
```

### Step 3: Health Check Endpoint

```python
# apps/custom_forms/views.py (add to existing views)
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db import connection

@api_view(['GET'])
def health_check(request):
    """Health check endpoint for custom forms"""
    try:
        # Check database connectivity
        with connection.cursor()