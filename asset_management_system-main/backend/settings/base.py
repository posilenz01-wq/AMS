"""
Base settings for Asset Management System project.
"""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent
# Django Directory which is calculated by this file location
DJANGO_DIR = Path(__file__).resolve().parent.parent

# Django Directory which is calculated by this file location
DJANGO_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "django-insecure-default-key-for-development"
)

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# Application definition

INSTALLED_APPS = []

SHARED_APPS = [

    # Must be the first app in INSTALLED_APPS (and before django.contrib.staticfiles).
    # Makes `manage.py runserver` ASGI/WebSocket-aware — without it, runserver is the
    # plain WSGI dev server and silently 404s on the `ws/notifications/` route instead
    # of upgrading the connection. See backend/asset_management_system/asgi.py.
    "daphne",

    # Django apps
    "django.contrib.admin",
    "django_prometheus",  # Prometheus metrics — exposes /metrics endpoint
    # Infrastructure apps — process-level, loaded once, not per-tenant.
    # Must appear before project apps so OTEL patches are applied first.
    "apps.observability",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "django_filters",
    "mptt",
    # "guardian",
    "channels",
    "drf_yasg",
    "storages",
    "simple_history",
]

ADMIN_SPECIFIC_APPS = [
    "apps.multi_tenancy",
]

# Warning! Consider carefully before adding any app here.
# Apps that are specific to each tenant
TENANT_SPECIFIC_APPS = [
    *SHARED_APPS,

    # System apps
    'mptt',

    # Project apps
    "apps.assets",
	"apps.assets.categories",
	"apps.assets.depreciations",
	"apps.assets.insurances",
	"apps.assets.maintenance",
	"apps.assets.manufacturers",
	"apps.assets.repairs",
	"apps.assets.transfers",
    "apps.assets.warranties",
    "apps.assets.purchase_info",
    "apps.assets.financial_info",
	"apps.company",
	"apps.documents",
	"apps.suppliers",
    "apps.users",
    "apps.reporting",
    "apps.dashboard",
    "apps.notifications",
    "apps.transactions",
    "apps.master",
    "apps.rfid",
    "apps.core",
    "apps.workflows",
    "apps.schedule",
    "apps.audits",
    "apps.assets.disposals",
    "apps.tenants",
    "apps.bulk_uploads",
    "apps.floor_plans",
    "apps.custom_forms",
    "apps.table_config",
    "apps.permits",
    "apps.assets.asset_tag_template",
]

# Runtime: load everything for normal app use.
# dict.fromkeys (not set()) so app order is preserved deterministically — Django loads
# apps in INSTALLED_APPS order, and daphne's own system check requires "daphne" to
# appear before "django.contrib.staticfiles"; a plain set() would shuffle that order
# unpredictably per-process (str hash randomization) and could break WebSocket support.
INSTALLED_APPS = list(dict.fromkeys(ADMIN_SPECIFIC_APPS + TENANT_SPECIFIC_APPS))

# ---------------------------------------------------------------------------
# Infrastructure provider: "azure" (default) → Auth0 | "onpremise" → Authentik
# Set INFRA_PROVIDER environment variable at runtime.
# ---------------------------------------------------------------------------
INFRA_PROVIDER = os.environ.get("INFRA_PROVIDER", "azure")

# Auth provider middleware — swapped based on deployment mode.
# Cloud  : Auth0   middleware/auth0.py
# On-prem: Authentik middleware/authentik.py
if INFRA_PROVIDER == "onpremise":
    _AUTH_SSO_MIDDLEWARE = "middleware.authentik.AuthentikMiddleware"
else:
    _AUTH_SSO_MIDDLEWARE = "middleware.auth0.Auth0Middleware"

MIDDLEWARE = [
    "django_prometheus.middleware.PrometheusBeforeMiddleware",  # Must be FIRST
    "middleware.debug_auth.DebugAuthMiddleware",
    "middleware.application_flag.ApplicationFlagMiddleware",
    "apps.multi_tenancy.middleware.TenantMiddleware",
    "middleware.request_logging.RequestLoggingMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    _AUTH_SSO_MIDDLEWARE,  # cloud → Auth0Middleware | onpremise → AuthentikMiddleware
    "middleware.token_validation.TokenValidationMiddleware",
    "apps.multi_tenancy.middleware.TenantAwareAuthenticationMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",  # can't avoid so must in include or override.
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.SecurityHeadersMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",

    "middleware.company_filter.CompanyFilterMiddleware",
    "middleware.file_upload_middleware.FileUploadMiddleware",
    "middleware.observability_middleware.ObservabilityMiddleware",  # Custom tenant/trace metrics
    "django_prometheus.middleware.PrometheusAfterMiddleware",  # Must be LAST
]

#  Multi-Tenant Transaction Atomic Requests
# TENANT_ATOMIC_REQUESTS = False  # Please test before enabling | Set to True if you want each tenant request to be atomic

# Workflow Triggering Configuration
WORKFLOW_TRIGGERING_ENABLED = True

ROOT_URLCONF = "asset_management_system.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "asset_management_system.wsgi.application"
ASGI_APPLICATION = "asset_management_system.asgi.application"

# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("ADMIN_POSTGRES_DB", "asset_management_admin"),
        "USER": os.environ.get("ADMIN_POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("ADMIN_POSTGRES_PASSWORD", "postgres"),
        "HOST": os.environ.get("ADMIN_POSTGRES_HOST", "postgres_admin_ams_instance"),
        "PORT": os.environ.get("ADMIN_POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 600,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "connect_timeout": 5,

            # # TCP keepalive settings
            # 'keepalives': 1,
            # 'keepalives_idle': 30,      # Start keepalive after 30s idle
            # 'keepalives_interval': 10,  # Keepalive packet every 10s
            # 'keepalives_count': 5,      # Give up after 5 failed keepalives
            
            # Application name for monitoring
            'application_name': 'django_ams',
        }
    },
    # "tenant_321cedb2-2511-4358-8326-95e47f4b483d": {
    #     "ENGINE": "django.db.backends.postgresql",
    #     "NAME": os.environ.get("POSTGRES_DB", "asset_management"),
    #     "USER": os.environ.get("POSTGRES_USER", "postgres"),
    #     "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
    #     "HOST": os.environ.get("POSTGRES_HOST", "postgres_ams_instance"),
    #     "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    # }
}

DATABASE_ROUTERS = [
    "apps.multi_tenancy.db_router.TenantDatabaseRouter"
    ]

# Cache
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.environ.get("REDIS_URL", "redis://redis_ams_instance:6379/1"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}

# Channels — transport selected by WS_TRANSPORT env var (redis | memory)
from settings.channels import CHANNEL_LAYERS  # noqa: E402  (re-exported)

# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Custom user model
AUTH_USER_MODEL = "users.User" # auth.User

# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default file storage - Use Azure Blob Storage
DEFAULT_FILE_STORAGE = "storages.backends.azure_storage.AzureStorage"

# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# DRF authentication class — Auth0Authentication by default; swapped to
# AuthentikAuthentication further down in the single INFRA_PROVIDER switch
# block (see INFRA_PROVIDER below).
_AUTH_DRF_CLASS = "middleware.auth0.Auth0Authentication"

# REST Framework settings
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.multi_tenancy.middleware.AdminPortalAuthentication",
        _AUTH_DRF_CLASS,  # cloud → Auth0Authentication | onpremise → AuthentikAuthentication
        "middleware.token_validation.ExtendedTokenAuthentication",

        # "rest_framework_simplejwt.authentication.JWTAuthentication",  # Commented out as we're using Auth0 now
        # 'rest_framework.authentication.SessionAuthentication',
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardResultsSetPagination",   #rest_framework.pagination.PageNumberPagination
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "apps.core.filters.DisposedAssetFilterBackend",
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {"anon": "1000000/day", "user": "10000000/day"},
    "EXCEPTION_HANDLER": "apps.core.utils.custom_exception_handler",
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_SCHEMA_CLASS": "rest_framework.schemas.openapi.AutoSchema",
}

# Swagger settings
SWAGGER_SETTINGS = {
    "SECURITY_DEFINITIONS": {
        "Bearer": {"type": "apiKey", "name": "Authorization", "in": "header"}
    },
    "USE_SESSION_AUTH": False,
    "PERSIST_AUTH": True,
    "REFETCH_SCHEMA_WITH_AUTH": True,
    "REFETCH_SCHEMA_ON_LOGOUT": True,
    "DEFAULT_AUTO_SCHEMA_CLASS": "apps.core.swagger.SafeSwaggerAutoSchema",
    "DEFAULT_GENERATOR_CLASS": "apps.core.swagger.SafeOpenAPISchemaGenerator",
    "DEFAULT_FILTER_INSPECTORS": [
        'drf_yasg.inspectors.CoreAPICompatInspector',
    ],
    "DEFAULT_PAGINATOR_INSPECTORS": [
        'drf_yasg.inspectors.DjangoRestResponsePagination',
        'drf_yasg.inspectors.CoreAPICompatInspector',
    ],
    "VALIDATOR_URL": None,
}

# Frontend base URL — used to build email action links (e.g. workflow approval buttons)
FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL", "https://example.com")

# Admin frontend base URL — used to redirect after OAuth2 callbacks
ADMIN_FRONTEND_URL = os.environ.get("ADMIN_FRONTEND_URL", "http://ap.example.com")

# Auth0 Settings (cloud deployments only — always loaded so existing code never breaks)
AUTH0_DOMAIN = os.environ.get("AUTH0_DOMAIN", "your-auth0-domain.auth0.com")
AUTH0_API_IDENTIFIER = os.environ.get("AUTH0_API_IDENTIFIER", "your-api-identifier")
AUTH0_CLIENT_ID = os.environ.get("AUTH0_CLIENT_ID", "your-client-id")
AUTH0_CLIENT_SECRET = os.environ.get("AUTH0_CLIENT_SECRET", "your-client-secret")

# Auth0 Management API Settings
AUTH0_MANAGEMENT_CLIENT_ID = os.environ.get("AUTH0_MANAGEMENT_CLIENT_ID", "")
AUTH0_MANAGEMENT_CLIENT_SECRET = os.environ.get("AUTH0_MANAGEMENT_CLIENT_SECRET", "")

# =============================================================================
# Authentik OIDC settings  (INFRA_PROVIDER=onpremise)
# Values come from .env.onprem — see that file for setup instructions.
# =============================================================================
OIDC_RP_CLIENT_ID = os.environ.get("OIDC_RP_CLIENT_ID", "")
OIDC_RP_CLIENT_SECRET = os.environ.get("OIDC_RP_CLIENT_SECRET", "")
OIDC_OP_JWKS_ENDPOINT = os.environ.get("OIDC_OP_JWKS_ENDPOINT", "")
# Issuer URL for JWT 'iss' claim verification. Leave empty to skip verification
# (acceptable during initial on-prem setup; set once Authentik is stable).
OIDC_OP_ISSUER = os.environ.get("OIDC_OP_ISSUER", "")

# Admin Portal is a SEPARATE Authentik application/provider (slug `ams-admin`)
# from the Tenant Portal (`ams`). With Authentik's "Each provider has a different
# issuer, based on the application slug" mode, admin tokens carry a different
# `iss` and `aud` than tenant tokens. The backend must accept BOTH, so the admin
# provider's client id + issuer are configured here in addition to the tenant
# values above. See docs/onprem/authentik_initial_setup.md, Steps 10 & 12.
OIDC_RP_CLIENT_ID_ADMIN = os.environ.get("OIDC_RP_CLIENT_ID_ADMIN", "")
OIDC_OP_ISSUER_ADMIN = os.environ.get("OIDC_OP_ISSUER_ADMIN", "")
# Optional: the admin provider's JWKS endpoint. Only needed if the two providers
# use DIFFERENT signing keys. With the documented shared "authentik Self-signed
# Certificate" both apps expose the same key, so this can be left empty.
OIDC_OP_JWKS_ENDPOINT_ADMIN = os.environ.get("OIDC_OP_JWKS_ENDPOINT_ADMIN", "")

# Whitelists used by middleware.authentik._validate_oidc_token to accept tokens
# from either provider. Blanks are dropped so that when NOTHING is configured the
# corresponding claim check is skipped (preserves the initial-setup behavior).
OIDC_ALLOWED_AUDIENCES = {v for v in (OIDC_RP_CLIENT_ID, OIDC_RP_CLIENT_ID_ADMIN) if v}
OIDC_ALLOWED_ISSUERS = {v for v in (OIDC_OP_ISSUER, OIDC_OP_ISSUER_ADMIN) if v}
OIDC_JWKS_ENDPOINTS = [v for v in (OIDC_OP_JWKS_ENDPOINT, OIDC_OP_JWKS_ENDPOINT_ADMIN) if v]

# Authentik Management API (admin operations: user/group CRUD on on-prem)
AUTHENTIK_URL = os.environ.get('AUTHENTIK_URL', '')
AUTHENTIK_API_TOKEN = os.environ.get('AUTHENTIK_API_TOKEN', '')
# Slug of the Authentik enrollment flow used for user invitations
AUTHENTIK_INVITATION_FLOW = os.environ.get('AUTHENTIK_INVITATION_FLOW', 'default-enrollment')

# JWT Settings (kept for reference but not used with Auth0)
# SIMPLE_JWT = {
#     "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
#     "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
#     "ROTATE_REFRESH_TOKENS": True,
#     "BLACKLIST_AFTER_ROTATION": True,
#     "AUTH_HEADER_TYPES": ("Bearer",),
#     "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
#     "USER_ID_FIELD": "id",
#     "USER_ID_CLAIM": "user_id",
# }

# CORS settings
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://localhost:3001",
]

CORS_ALLOW_CREDENTIALS = True

# Add CSRF trusted origins to allow Swagger access
CSRF_TRUSTED_ORIGINS = ["http://localhost:8000", "http://127.0.0.1"]

# Celery settings
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://redis_ams_instance:6379/3")
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND", "redis://redis_ams_instance:6379/3"
)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

# Hard/soft time limits so a stuck task (e.g. a huge report export) is killed
# and reported as failed instead of hanging the worker indefinitely.
CELERY_TASK_TIME_LIMIT = int(os.environ.get("CELERY_TASK_TIME_LIMIT", 1200))  # 20 min, SIGKILL
CELERY_TASK_SOFT_TIME_LIMIT = int(os.environ.get("CELERY_TASK_SOFT_TIME_LIMIT", 900))  # 15 min, raises SoftTimeLimitExceeded

# Tenant database provisioning (multi_tenancy.tasks.database_creation) runs
# `terraform apply`, and managed database creation alone can take 15-30 min, so
# it gets its own, longer limits instead of the global ones above. The gap
# between soft and hard leaves time for the failure cleanup (terraform destroy)
# before the SIGKILL. The terraform subprocess timeout sits between the two so
# the soft limit is always what ends a stuck run first.
TENANT_DB_PROVISIONING_SOFT_TIME_LIMIT = int(os.environ.get("TENANT_DB_PROVISIONING_SOFT_TIME_LIMIT", 3600))  # 60 min
TENANT_DB_PROVISIONING_TIME_LIMIT = int(os.environ.get("TENANT_DB_PROVISIONING_TIME_LIMIT", 4950))  # 82.5 min, SIGKILL
TERRAFORM_COMMAND_TIMEOUT = int(os.environ.get("TERRAFORM_COMMAND_TIMEOUT", 4050))  # 67.5 min per terraform command

# Redis only redelivers an unacknowledged message after visibility_timeout
# (kombu default: 1 h). Keep it above the longest task hard limit above so a
# long-running provisioning task is never redelivered to a second worker.
CELERY_BROKER_TRANSPORT_OPTIONS = {"visibility_timeout": 5850}  # 97.5 min

# Import Celery beat schedule
from .celery_beat import CELERY_BEAT_SCHEDULE

# RabbitMQ (RFID scan ingestion - see apps/rfid/middleware/async_worker.py)
# This is a separate broker from CELERY_BROKER_URL/CACHES above: it's the
# standalone RabbitMQ instance that rfid-middleware/ (a separate service, not
# part of this Django project) publishes raw tag scans to, one dedicated
# queue per tenant. Not used by Celery.
RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.environ.get("RABBITMQ_PORT", 5672))
RABBITMQ_VHOST = os.environ.get("RABBITMQ_VHOST", "/")
RABBITMQ_USERNAME = os.environ.get("RABBITMQ_USERNAME", "guest")
RABBITMQ_PASSWORD = os.environ.get("RABBITMQ_PASSWORD", "guest")

# MQTT (Mosquitto Dynamic Security broker - see docker-compose.admin.yml's
# standalone mosquitto service and mosquitto/README.md). Different consumers
# of these:
#   - MQTT_HOST/MQTT_PORT are what every actual MQTT connection this backend
#     makes uses - apps.core.mqtt_security.MosquittoDynSecBroker's admin
#     connection (via apps.rfid.services.reader_mqtt_credential_service).
#     Typically an internal/docker-network address (e.g. the "mosquitto"
#     service name), not necessarily reachable from outside.
#   - MQTT_ADMIN_USERNAME/MQTT_ADMIN_PASSWORD are backend-internal only, used
#     by that same admin connection to administer the broker's Dynamic
#     Security plugin (create/revoke reader credentials, roles, ACLs). Must
#     match the admin account mosquitto/.env's DYNSEC_ADMIN_USERNAME/PASSWORD
#     provisions - never exposed to the frontend or any reader device.
#   - MQTT_PUBLIC_HOST is display-only: the address shown to a reader device/
#     operator via Reader.mqtt_config (apps/rfid/models.py) and the frontend's
#     Reader MQTT Configuration dialog, i.e. where a physical reader should
#     actually point its own MQTT client. No connection from this backend
#     ever uses it. Defaults to MQTT_HOST, which is correct when both this
#     backend and reader devices reach the broker the same way (e.g. local/
#     dev) - override it whenever they don't (e.g. reader devices reach the
#     broker via a public hostname/IP this backend's own internal connection
#     doesn't use).
MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", 1883))
MQTT_PUBLIC_HOST = os.environ.get("MQTT_PUBLIC_HOST", MQTT_HOST)
MQTT_ADMIN_USERNAME = os.environ.get("MQTT_ADMIN_USERNAME", "")
MQTT_ADMIN_PASSWORD = os.environ.get("MQTT_ADMIN_PASSWORD", "")

# How long a given (tenant, reader, payload) combination is treated as a
# duplicate scan and skipped rather than written to RFIDTransaction.
RFID_SCAN_DEDUP_WINDOW_SECONDS = int(os.environ.get("RFID_SCAN_DEDUP_WINDOW_SECONDS", 5))

# How long the RFID scan consumer caches ClientOrganization/Reader lookups
# in-process before re-querying (see apps/rfid/middleware/async_worker.py).
RFID_WORKER_LOOKUP_CACHE_TTL_SECONDS = int(os.environ.get("RFID_WORKER_LOOKUP_CACHE_TTL_SECONDS", 300))

# How long the RFID scan consumer waits before retrying after losing its
# RabbitMQ connection (missed heartbeat, network blip, broker restart), so it
# doesn't hot-loop against a broker that's still unreachable.
RFID_WORKER_RECONNECT_DELAY_SECONDS = int(os.environ.get("RFID_WORKER_RECONNECT_DELAY_SECONDS", 5))

# RFID scan consumer batching: scans for a given tenant are buffered and
# written via bulk_create() instead of one INSERT per scan, flushed whichever
# comes first - the batch reaching this size, or this many seconds elapsing
# since the batch's first scan (bounds worst-case write latency).
RFID_SCAN_BATCH_SIZE = int(os.environ.get("RFID_SCAN_BATCH_SIZE", 200))
RFID_SCAN_BATCH_FLUSH_INTERVAL_SECONDS = float(os.environ.get("RFID_SCAN_BATCH_FLUSH_INTERVAL_SECONDS", 0.5))

# Warehouse RFID scan -> Asset.last_scanned_at/last_scanned_location sync
# (apps/rfid/tasks.py: process_warehouse_scans / process_warehouse_scans_for_tenant).
# Asset is only updated once per threshold window per asset (unless the
# scanned location changes), so the periodic 5-minute task doesn't create a
# new assets_asset_changehistory-bound write on every tick. The window itself
# is per-reader (Reader.threshold_time, seconds - apps/rfid/models.py), not a
# tenant-wide setting.
RFID_WAREHOUSE_SCAN_BATCH_SIZE = int(os.environ.get("RFID_WAREHOUSE_SCAN_BATCH_SIZE", 2000))
RFID_WAREHOUSE_SCAN_LOCK_TTL_SECONDS = int(os.environ.get("RFID_WAREHOUSE_SCAN_LOCK_TTL_SECONDS", 270))
# Readers stream continuously, so the claim-batch loop can't rely on "no rows
# left" to terminate - a busy tenant could feed it new unprocessed rows
# faster than it can drain them. This caps how long one run keeps draining
# backlog before deferring the rest to the next tick (safely under both the
# 5-minute beat cadence and the lock TTL above), so this task can never hang
# a worker's graceful shutdown during a deploy.
RFID_WAREHOUSE_SCAN_MAX_RUNTIME_SECONDS = int(
    os.environ.get("RFID_WAREHOUSE_SCAN_MAX_RUNTIME_SECONDS", 180)
)

# Entry/Exit RFID gate scan -> open Transfer/Activity matching
# (apps/rfid/tasks.py: process_gate_scans / process_gate_scans_for_tenant).
# This is the SAFETY-NET sweep, not the low-latency path - scans are matched
# immediately at ingestion via rfid.match_gate_scans_immediate (dispatched
# from apps/rfid/middleware/async_worker.py), which has no settings here of
# its own since it only ever processes the specific ids it was handed, not
# an open-ended batch. This sweep runs every 5 minutes (same cadence as the
# warehouse sync below) purely to catch scans whose immediate dispatch was
# lost, so batch size stays modest - gate volume is inherently lower than
# warehouse presence pings, and each row does real per-scan work (asset/
# vehicle lookup, open-request lookup, a locked status write) rather than a
# cheap bulk update.
RFID_GATE_SCAN_BATCH_SIZE = int(os.environ.get("RFID_GATE_SCAN_BATCH_SIZE", 200))
RFID_GATE_SCAN_LOCK_TTL_SECONDS = int(os.environ.get("RFID_GATE_SCAN_LOCK_TTL_SECONDS", 270))
RFID_GATE_SCAN_MAX_RUNTIME_SECONDS = int(os.environ.get("RFID_GATE_SCAN_MAX_RUNTIME_SECONDS", 180))

# Logging
# JSON format is active in production so Promtail/Loki can parse structured fields
# (tenant_id, trace_id, level) and enable per-tenant log queries.
# Set LOG_FORMAT=verbose locally if you want human-readable output.
_LOG_FORMAT = os.environ.get("LOG_FORMAT", "json")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        # ObservabilityJsonFormatter injects trace_id / tenant_id / service AND
        # renames asctime→timestamp, levelname→level in one class.  This avoids
        # two separate dictConfig failure modes:
        #   (a) rename_fields kwarg silently ignored when passed via "()"-factory
        #       because dictConfig uses "format" key, not "fmt".
        #   (b) handler-level filter silently dropped when the filter class fails
        #       to import at dictConfig setup time.
        "json": {
            "()": "middleware.log_filters.ObservabilityJsonFormatter",
        },
        "verbose": {
            "format": "{asctime} [{levelname:<7}] {module}: {name}: {message}",
            "datefmt": "%H:%M:%S",
            "style": "{",
        },
    },
    "filters": {},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": _LOG_FORMAT,
            # No "filters" entry needed — ObservabilityJsonFormatter handles injection.
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "django.db.backends": {
            "handlers": ["console"],
            "level": "WARNING",  # Suppress per-query SQL noise
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": os.environ.get("APP_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "celery": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "request_tracker": {
            "handlers": ["console"],
            "level": os.environ.get("REQUEST_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}

# Authentication backends
AUTHENTICATION_BACKENDS = (
    "django.contrib.auth.backends.ModelBackend",  # Default Django backend
    # "guardian.backends.ObjectPermissionBackend",  # Guardian backend for object permissions
)

# Security settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Azure Key Vault settings

AZURE_SUBSCRIPTION_ID = os.environ.get("AZURE_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000")
AZURE_TENANT_ID = os.environ.get("AZURE_TENANT_ID", "00000000-0000-0000-0000-000000000000")
AZURE_CLIENT_ID = os.environ.get("AZURE_CLIENT_ID", "00000000-0000-0000-0000-000000000000")
AZURE_CLIENT_SECRET = os.environ.get("AZURE_CLIENT_SECRET", "contact the devops please")
AZURE_KEY_VAULT_URL = os.environ.get("AZURE_KEY_VAULT_URL", "https://vault.example.com/")

# ── Secret-store backend ───────────────────────────────────────────────────────
# THIS IS THE ONE PLACE to switch the secrets backend for the entire application.
#
#   "azure"      →  Azure Key Vault  (default, cloud deployments)
#   "hashicorp"  →  HashiCorp Vault  (on-premises / hybrid deployments)
#
# Set via environment variable so no code change is needed between environments.
SECRETS_BACKEND = os.environ.get("SECRETS_BACKEND", "azure")

# HashiCorp Vault settings (only required when SECRETS_BACKEND=hashicorp)
HASHICORP_VAULT_URL         = os.environ.get("HASHICORP_VAULT_URL", "")
# Token auth (dev/CI only — leave blank to use AppRole instead)
HASHICORP_VAULT_TOKEN       = os.environ.get("HASHICORP_VAULT_TOKEN", "") or None
# AppRole credentials (production on-prem — mutually exclusive with HASHICORP_VAULT_TOKEN)
HASHICORP_VAULT_ROLE_ID     = os.environ.get("HASHICORP_VAULT_ROLE_ID", "") or None
HASHICORP_VAULT_SECRET_ID   = os.environ.get("HASHICORP_VAULT_SECRET_ID", "") or None
# Kubernetes auth role (in-cluster deployments only)
HASHICORP_VAULT_ROLE        = os.environ.get("HASHICORP_VAULT_ROLE", "") or None
# KV v2 engine mount point — hardcoded to the 'ams' engine; not configurable via env
HASHICORP_VAULT_MOUNT       = "ams"
# Path prefix for all secrets, e.g. "assetmgmt/production"
HASHICORP_VAULT_PATH_PREFIX = os.environ.get("HASHICORP_VAULT_PATH_PREFIX", "assetmgmt")

# Google Secret Manager settings (only required when INFRA_PROVIDER=google)
GOOGLE_CLOUD_PROJECT_ID        = os.environ.get("GOOGLE_CLOUD_PROJECT_ID", "")
GOOGLE_APPLICATION_CREDENTIALS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "") or None

# AWS Secrets Manager settings (only required when INFRA_PROVIDER=aws)
AWS_SECRETS_REGION = os.environ.get("AWS_SECRETS_REGION", "")
# ──────────────────────────────────────────────────────────────────────────────

# ── Object storage (S3 / MinIO) ────────────────────────────────────────────────
# Consumed by django-storages AND on-prem tenant provisioning. Application code
# MUST read these via settings (never os.environ directly). In containers the
# values are injected as environment variables (see docker-compose).
USE_S3                  = os.environ.get("USE_S3", "False").lower() == "true"
AWS_S3_ENDPOINT_URL     = os.environ.get("AWS_S3_ENDPOINT_URL", "")
# Browser-reachable MinIO endpoint used ONLY to sign presigned URLs (host is part
# of the SigV4 signature, so it must match what the browser actually connects to).
# AWS_S3_ENDPOINT_URL above stays the Docker/K8s-internal address used for the
# backend's own direct calls. Falls back to AWS_S3_ENDPOINT_URL when unset.
AWS_S3_PUBLIC_ENDPOINT_URL = os.environ.get("AWS_S3_PUBLIC_ENDPOINT_URL", "")
AWS_ACCESS_KEY_ID       = os.environ.get("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY   = os.environ.get("AWS_SECRET_ACCESS_KEY", "")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "ams-assets")
AWS_S3_REGION_NAME      = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")

# ── RFID middleware API auth ────────────────────────────────────────────────────
DJANGO_API_KEY   = os.environ.get("DJANGO_API_KEY", "pXXzueoFKLr9RgRFAKp9RvFDIFXtz2jzkHXW4PIcpEI")
DJANGO_CLIENT_ID = os.environ.get("DJANGO_CLIENT_ID", "rfid-middleware")

# ── Observability (OpenTelemetry) ───────────────────────────────────────────────
OTEL_EXPORTER_OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
OTEL_SERVICE_NAME           = os.environ.get("OTEL_SERVICE_NAME", "asset-management-backend")
APP_VERSION                 = os.environ.get("APP_VERSION", "1.0.0")
APP_LOG_LEVEL               = os.environ.get("APP_LOG_LEVEL", "INFO")
DJANGO_LOG_LEVEL            = os.environ.get("DJANGO_LOG_LEVEL", "INFO")
# ──────────────────────────────────────────────────────────────────────────────



# Environment Name
ENVIRONMENT = os.environ.get("ENVIRONMENT", "local")

# File size limits (in bytes)
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", "200")) * 1024 * 1024  # 200MB


# Allowed file types
ALLOWED_DOCUMENT_TYPES = [
    "application/pdf",  # PDF
    "application/msword",  # DOC
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # DOCX
    "application/vnd.ms-excel",  # XLS
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # XLSX
    "text/plain",  # TXT
    "application/zip",  # ZIP
    "application/x-rar-compressed",  # RAR
]

ALLOWED_IMAGE_TYPES = [
    "image/jpeg",  # JPEG, JPG
    "image/png",  # PNG
    "image/gif",  # GIF
    "image/bmp",  # BMP
    "image/tiff",  # TIFF
    "image/webp",  # WEBP
]
ALLOWED_FILE_TYPES = ALLOWED_DOCUMENT_TYPES + ALLOWED_IMAGE_TYPES

# File type categories for organization
FILE_CATEGORIES = {
    'image': {
        'extensions': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg'],
        'max_size_mb': 5
    },
    'file': {
        'extensions': ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt'],
        'max_size_mb': 50
    },
    'archive': {
        'extensions': ['.zip', '.rar', '.7z', '.tar', '.gz'],
        'max_size_mb': 1024
    },
    'media': {
        'extensions': ['.mp4', '.avi', '.mkv', '.mov', '.mp3', '.wav', '.flac'],
        'max_size_mb': 200
    },
    # Below floorplan specific can't be declared as it raise file_type related bug issues. Need a workaround.
    # 'floor_plan': {
    #     'extensions': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.pdf'],
    #     'max_size_mb': 10
    # }
}

DATA_UPLOAD_MAX_MEMORY_SIZE = 104857600  # 100MB - Adjust as needed for larger file uploads

# =============================================================================
# Infrastructure provider — drives vault backend, auth middleware, and DRF
# authentication class selection at process start.
#
# Values : azure | google | aws | onpremise
# Default: azure  (all cloud deployments use Auth0 + cloud-vendor vault)
# On-prem: onpremise (swaps Auth0 → Authentik; vault → HashiCorp)
#
# Set INFRA_PROVIDER in your .env file (see .env.example / .env.onprem.example).
# =============================================================================
INFRA_PROVIDER = os.environ.get("INFRA_PROVIDER", "azure").lower()

if INFRA_PROVIDER == "onpremise":
    # Replace Auth0Middleware with AuthentikMiddleware, preserving its position
    # and order in the stack so TenantMiddleware still runs after it.
    MIDDLEWARE = [
        "middleware.authentik.AuthentikMiddleware"
        if m == "middleware.auth0.Auth0Middleware" else m
        for m in MIDDLEWARE
    ]

    # Replace Auth0Authentication with AuthentikAuthentication.
    # AdminPortalAuthentication and ExtendedTokenAuthentication are unchanged.
    REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = [
        "apps.multi_tenancy.middleware.AdminPortalAuthentication",
        "middleware.authentik.AuthentikAuthentication",
        "middleware.token_validation.ExtendedTokenAuthentication",
    ]

# For azure / google / aws: existing MIDDLEWARE and REST_FRAMEWORK are unchanged.

# =============================================================================
# MCP server (apps/mcp_server) - separate ASGI process, see backend/mcp_server_asgi.py
# Cloud (Auth0) only for now. MCP_RESOURCE_URL doubles as the Auth0 API identifier
# for the dedicated "AMS MCP API" (NOT AUTH0_API_IDENTIFIER).
# =============================================================================
MCP_RESOURCE_URL = os.environ.get("MCP_RESOURCE_URL", "")  # e.g. https://mcp.example.com/mcp
MCP_REQUIRED_SCOPES = [s for s in os.environ.get("MCP_REQUIRED_SCOPES", "").split() if s]
MCP_ALLOWED_HOSTS = [h for h in os.environ.get("MCP_ALLOWED_HOSTS", "localhost:*,127.0.0.1:*").split(",") if h]
MCP_ALLOWED_ORIGINS = [o for o in os.environ.get("MCP_ALLOWED_ORIGINS", "").split(",") if o]
MCP_ENABLE_ASSET_TOOLS = os.environ.get("MCP_ENABLE_ASSET_TOOLS", "true").lower() == "true"
# Per (org, user) tool calls per minute; 0 disables. Uses the default (Redis) cache.
MCP_RATE_LIMIT_PER_MINUTE = int(os.environ.get("MCP_RATE_LIMIT_PER_MINUTE", "60"))
# true (default): the AI only sees opaque ref_... ids (apps/mcp_server/refs.py). false: raw UUIDs are returned/accepted.
MCP_MASK_IDS = os.environ.get("MCP_MASK_IDS", "true").lower() == "true"
