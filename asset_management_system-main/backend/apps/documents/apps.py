"""
Assets app configuration.
"""

from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    """Configuration for the documents app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.documents"
    verbose_name = "Documents"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.documents.signals  # noqa
