"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetsConfig(AppConfig):
    """Configuration for the assets app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets"
    verbose_name = "Asset Management"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.signals  # noqa
