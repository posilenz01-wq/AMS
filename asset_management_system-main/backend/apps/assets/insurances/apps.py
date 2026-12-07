"""
Assets app configuration.
"""

from django.apps import AppConfig


class AssetInsurancesConfig(AppConfig):
    """Configuration for the asset insurances app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.assets.insurances"
    verbose_name = "Asset Insurances"

    def ready(self):
        """Import signals when the app is ready."""
        import apps.assets.insurances.signals  # noqa
