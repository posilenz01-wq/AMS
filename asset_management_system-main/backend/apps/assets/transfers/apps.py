"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetTransfersConfig(AppConfig):
    """Configuration for the asset transfers app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.transfers"
    verbose_name = "Asset Transfers"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.transfers.signals  # noqa
