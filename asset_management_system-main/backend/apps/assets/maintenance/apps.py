"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetMaintenanceConfig(AppConfig):
    """Configuration for the asset maintenance app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.maintenance"
    verbose_name = "Asset Maintenance"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.maintenance.signals  # noqa
