"""
Run the RFID scan consumer (RabbitMQ -> Django, one dedicated queue per tenant).
"""

from django.core.management.base import BaseCommand

from apps.rfid.middleware.async_worker import run


class Command(BaseCommand):
    help = "Consume raw RFID scans from RabbitMQ and write them into RFIDTransaction."

    def handle(self, *args, **options):
        run()
