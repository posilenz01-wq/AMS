"""
Assets app configuration.
"""

from django.apps import AppConfig


class CompanyConfig(AppConfig):
    """Configuration for the company app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.company"
    verbose_name = "Company Management"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.company.signals  # noqa
