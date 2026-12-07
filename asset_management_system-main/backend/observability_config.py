"""
Observability Configuration for Asset Management System
Includes Prometheus metrics, OpenTelemetry tracing, and structured logging
"""

import logging
from django.conf import settings
from pythonjsonlogger import jsonlogger
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION, DEPLOYMENT_ENVIRONMENT
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor


def setup_structured_logging():
    """
    Configure structured JSON logging for better log aggregation in Loki
    """
    log_level = settings.APP_LOG_LEVEL
    
    # Create JSON formatter
    json_formatter = jsonlogger.JsonFormatter(
        fmt='%(asctime)s %(name)s %(levelname)s %(message)s %(pathname)s %(lineno)d',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Console handler with JSON formatting
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(json_formatter)
    root_logger.addHandler(console_handler)
    
    # Add context to all logs
    logging.LoggerAdapter(root_logger, {
        'environment': settings.ENVIRONMENT,
        'service': 'asset-management-backend',
        'version': settings.APP_VERSION
    })
    
    return root_logger


def setup_opentelemetry_tracing():
    """
    Configure OpenTelemetry distributed tracing with Tempo backend
    """
    # Only enable tracing if OTLP endpoint is configured
    otlp_endpoint = settings.OTEL_EXPORTER_OTLP_ENDPOINT

    if not otlp_endpoint:
        logging.warning("OpenTelemetry tracing disabled: OTEL_EXPORTER_OTLP_ENDPOINT not set")
        return None
    
    # Create resource with service information
    resource = Resource.create({
        SERVICE_NAME: settings.OTEL_SERVICE_NAME,
        SERVICE_VERSION: settings.APP_VERSION,
        DEPLOYMENT_ENVIRONMENT: settings.ENVIRONMENT,
        'cluster': 'asset-management-prod',
        'namespace': 'production'
    })
    
    # Create tracer provider
    tracer_provider = TracerProvider(resource=resource)
    
    # Configure OTLP exporter
    otlp_exporter = OTLPSpanExporter(
        endpoint=otlp_endpoint,
        insecure=True  # Use TLS in production
    )
    
    # Add span processor
    tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
    
    # Set global tracer provider
    trace.set_tracer_provider(tracer_provider)
    
    # Instrument Django
    DjangoInstrumentor().instrument()
    
    # Instrument database.
    # skip_dep_check=True is required because we install psycopg2-binary (a
    # different PyPI distribution name from psycopg2). The module is identical
    # at runtime but pkg_resources can't find "psycopg2" by that name, causing
    # a false DependencyConflict error and skipping instrumentation entirely.
    Psycopg2Instrumentor().instrument(skip_dep_check=True)
    
    # Instrument Redis
    RedisInstrumentor().instrument()
    
    # Instrument Celery
    CeleryInstrumentor().instrument()
    
    # Instrument HTTP requests
    RequestsInstrumentor().instrument()
    
    logging.info(f"OpenTelemetry tracing initialized with endpoint: {otlp_endpoint}")
    
    return tracer_provider


def setup_prometheus_metrics():
    """
    Configure Prometheus metrics collection
    This should be called in Django settings
    """
    # Metrics are configured via django-prometheus middleware
    # See MIDDLEWARE settings in Django configuration
    logging.info("Prometheus metrics configured via django-prometheus")


def initialize_observability():
    """
    Initialize all observability components.
    Called from apps.observability.ObservabilityConfig.ready().

    Structured JSON logging is configured via Django's LOGGING dict in
    settings/base.py (which wires the ObservabilityContextFilter that injects
    trace_id and tenant_id).  Do NOT call setup_structured_logging() here —
    doing so adds a second root-logger handler without the filter, causing every
    log line to be emitted twice and without trace/tenant context.
    """
    _logger = logging.getLogger(__name__)

    # Setup distributed tracing
    tracer_provider = setup_opentelemetry_tracing()
    if tracer_provider:
        _logger.info("Distributed tracing initialized")

    # Prometheus metrics are configured via django-prometheus middleware (no-op here)
    setup_prometheus_metrics()

    _logger.info("Observability stack fully initialized")


# Django settings additions for observability
OBSERVABILITY_MIDDLEWARE = [
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    # ... your existing middleware ...
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]

OBSERVABILITY_INSTALLED_APPS = [
    'django_prometheus',
]

# Logging configuration for Django
OBSERVABILITY_LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s %(pathname)s %(lineno)d'
        },
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'json',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': settings.DJANGO_LOG_LEVEL,
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': settings.DJANGO_LOG_LEVEL,
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
