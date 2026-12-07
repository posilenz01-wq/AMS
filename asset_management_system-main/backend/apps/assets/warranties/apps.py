"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetWarrantiesConfig(AppConfig):
    """Configuration for the asset warranties app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.warranties"
    verbose_name = "Asset Warranties"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.warranties.signals  # noqa
