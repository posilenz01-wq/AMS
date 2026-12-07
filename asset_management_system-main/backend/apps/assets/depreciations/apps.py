"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetDeprecationsConfig(AppConfig):
    """Configuration for the asset deprecations app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.depreciations"
    verbose_name = "Asset Depreciations"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.depreciations.signals  # noqa
