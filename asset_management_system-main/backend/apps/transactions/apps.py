from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class TransactionsConfig(AppConfig):
    name = "apps.transactions"
    verbose_name = _("Transactions")

    def ready(self):
        # Import signal handlers
        try:
            import apps.transactions.signals  # noqa
        except ImportError:
            pass
