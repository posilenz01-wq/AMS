"""
Documentation views for the API using Swagger/OpenAPI.
"""

from django.urls import re_path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions
from django.views.decorators.csrf import csrf_exempt
from .swagger import SafeOpenAPISchemaGenerator, SafeSwaggerAutoSchema
from .enhanced_swagger import EnhancedOpenAPISchemaGenerator, EnhancedSwaggerAutoSchema


def get_schema_view_instance():
    """
    Returns a schema view instance with AllowAny permission.

    This allows the API documentation to be accessed without authentication.

    Returns:
        SchemaView: A schema view instance for the API documentation.
    """
    return get_schema_view(
        openapi.Info(
            title="Asset Management API",
            default_version="v1",
            description="API documentation for the Asset Management System",
            terms_of_service="https://www.example.com/terms/",
            contact=openapi.Contact(email="contact@example.com"),
            license=openapi.License(name="BSD License"),
        ),
        public=True,
        permission_classes=[permissions.AllowAny],
        validators=["ssv"],  # Use a more lenient validator
        generator_class=EnhancedOpenAPISchemaGenerator,
    )


def get_swagger_urls():
    """
    Returns a list of URL patterns for Swagger documentation.

    Returns:
        list: A list of URL patterns for Swagger documentation.
    """
    schema_view = get_schema_view_instance()

    return [
        re_path(
            r"^swagger(?P<format>\.json|\.yaml)$",
            csrf_exempt(schema_view.without_ui(cache_timeout=0)),
            name="schema-json",
        ),
        re_path(
            r"^swagger/$",
            csrf_exempt(schema_view.with_ui("swagger", cache_timeout=0)),
            name="schema-swagger-ui",
        ),
        re_path(
            r"^redoc/$",
            csrf_exempt(schema_view.with_ui("redoc", cache_timeout=0)),
            name="schema-redoc",
        ),
    ]


# Removed old get_docs_view() function - using drf-yasg instead of old DRF documentation
