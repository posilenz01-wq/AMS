from django.apps import AppConfig
from django.db.backends.signals import connection_created
from django.utils import timezone

def store_last_connected(sender, connection, **kwargs):
    connection.last_connected = timezone.now()


class MultiTenancyConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.multi_tenancy'
    verbose_name = 'Multi-Tenancy'

    def ready(self):
        """
        Import signals when the app is ready.
        """
        import apps.multi_tenancy.signals  # noqa

        # Connect the signal to store the last connected time
        connection_created.connect(store_last_connected)

        from apps.multi_tenancy.services.webhook import (
            WebhookRegistry,
            
            #  Webhook handlers to register
            handle_user_registration,
            handle_payment_notification,
            handle_email_webhook
            )
        
        # Register sync handlers
        WebhookRegistry.register('user_registration', handle_user_registration, async_task=False)
        WebhookRegistry.register('email_webhook', handle_email_webhook, async_task=False)
        
        # Register async handlers (Celery tasks)
        WebhookRegistry.register('payment_notification', handle_payment_notification, async_task=True)