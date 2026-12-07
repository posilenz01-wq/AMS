"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetCategoriesConfig(AppConfig):
    """Configuration for the asset categories app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.categories"
    verbose_name = "Asset Categories"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.categories.signals  # noqa
