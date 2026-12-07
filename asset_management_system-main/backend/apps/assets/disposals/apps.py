"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetDisposalsConfig(AppConfig):
    """Configuration for the asset disposals app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.disposals"
    verbose_name = "Asset Disposals"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.disposals.signals  # noqa