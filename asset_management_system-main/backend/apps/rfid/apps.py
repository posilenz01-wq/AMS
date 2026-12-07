"""
Django app configuration for RFID app.
"""

from django.apps import AppConfig


class RFIDConfig(AppConfig):
    """
    Configuration for the RFID app.
    """
    name = 'apps.rfid'
    verbose_name = 'RFID Management'

    def ready(self):
        """
        Import signal handlers when the app is ready.
        This ensures that the signal handlers are connected when Django starts.
        """
        # Import signal handlers to register them
        import apps.rfid.signals  # noqa