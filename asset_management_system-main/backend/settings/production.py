"""
Production settings for Asset Management System project.
"""

import os
from django.core.exceptions import ImproperlyConfigured
from .base import *

# SECRET_KEY must be supplied via Azure Key Vault → CSI secrets store → env var DJANGO_SECRET_KEY.
# Never set a default here. If the env var is missing or still an insecure placeholder the app
# refuses to start, preventing accidental exposure.
_secret_key = os.environ.get('DJANGO_SECRET_KEY', '')
if not _secret_key:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY environment variable is not set. "
        "It must be injected from Azure Key Vault via the CSI secrets store."
    )
if _secret_key.startswith('django-insecure-'):
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY starts with 'django-insecure-'. "
        "Replace it with a cryptographically strong value from Azure Key Vault."
    )
SECRET_KEY = _secret_key

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

# CORS settings
CORS_ALLOWED_ORIGINS = os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',')

# Additional CORS settings for better compatibility
CORS_ALLOW_CREDENTIALS = True

# Allow all headers for production (can be restricted later)
CORS_ALLOW_ALL_HEADERS = True

# Allow common HTTP methods
CORS_ALLOWED_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# Expose headers that frontend might need
CORS_EXPOSE_HEADERS = [
    'Content-Type',
    'X-CSRFToken',
    'Authorization',
]

# Add CSRF trusted origins
CSRF_TRUSTED_ORIGINS = os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')

# SSL is terminated at the AKS ingress controller (nginx), not by Django.
# Django should NOT redirect HTTP→HTTPS — that is the ingress's job, and enabling
# SECURE_SSL_REDIRECT here would cause redirect loops behind the proxy.
# SECURE_PROXY_SSL_HEADER tells Django to trust the X-Forwarded-Proto header set
# by the ingress so that request.is_secure() returns True for all traffic.
SECURE_SSL_REDIRECT = False  # Ingress handles TLS termination — never redirect in Django
SILENCED_SYSTEM_CHECKS = ['security.W008']  # W008 is intentional: SSL at ingress, not Django

SESSION_COOKIE_SECURE = True
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_COOKIE_SECURE = True  # Site is HTTPS-only; secure flag prevents cookie theft over HTTP
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('ADMIN_POSTGRES_DB'),
        'USER': os.environ.get('ADMIN_POSTGRES_USER'),
        'PASSWORD': os.environ.get('ADMIN_POSTGRES_PASSWORD'),
        'HOST': os.environ.get('ADMIN_POSTGRES_HOST'),
        'PORT': os.environ.get('ADMIN_POSTGRES_PORT', '5432'),
        'CONN_MAX_AGE': 600,
    }
}

REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = os.environ.get('REDIS_PORT', '6379')
REDIS_DB = os.environ.get('REDIS_DB', '1')  # optional
REDIS_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"

# Cache
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
         'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'SERIALIZER': 'django_redis.serializers.pickle.PickleSerializer',
        }
    }
}

# Channels
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [os.environ.get('REDIS_URL')],
        },
    },
}

# Celery
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND')

# Email
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL')

# Static files
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Media files
if os.environ.get('USE_S3', 'False').lower() == 'true':
    # AWS settings
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME', 'us-east-1')
    AWS_DEFAULT_ACL = 'private'
    AWS_S3_CUSTOM_DOMAIN = None
    
    # S3 static settings
    STATICFILES_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    
    # S3 media settings
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'

# Logging is inherited from base.py (ObservabilityJsonFormatter with trace_id/tenant_id).
# DO NOT redefine LOGGING here — any override replaces the formatter entirely and loses
# the observability context injection.  Log levels are controlled via env vars:
#   DJANGO_LOG_LEVEL, APP_LOG_LEVEL, REQUEST_LOG_LEVEL  (default: INFO)


# Azure Settings for Tenant Provisioning
AZURE_SUBSCRIPTION_ID = os.environ.get('AZURE_SUBSCRIPTION_ID')
AZURE_TENANT_ID = os.environ.get('AZURE_TENANT_ID')
AZURE_CLIENT_ID = os.environ.get('AZURE_CLIENT_ID')
AZURE_CLIENT_SECRET = os.environ.get('AZURE_CLIENT_SECRET')
AZURE_KEY_VAULT_URL = os.environ.get('AZURE_KEY_VAULT_URL')
AZURE_LOCATION = os.environ.get('AZURE_LOCATION', 'East US')
AZURE_ENVIRONMENT = os.environ.get('AZURE_ENVIRONMENT', 'production')
