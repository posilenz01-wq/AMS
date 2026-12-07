"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetRepairsConfig(AppConfig):
    """Configuration for the asset repairs app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.repairs"
    verbose_name = "Asset Repairs"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.repairs.signals  # noqa
