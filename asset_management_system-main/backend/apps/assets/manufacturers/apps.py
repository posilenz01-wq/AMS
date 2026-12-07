"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetManufacturersConfig(AppConfig):
    """Configuration for the asset manufacturers app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.manufacturers"
    verbose_name = "Asset Manufacturers"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.manufacturers.signals  # noqa
