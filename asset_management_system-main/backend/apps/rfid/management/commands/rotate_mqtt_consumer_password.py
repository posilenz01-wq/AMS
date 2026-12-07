"""
Generate/rotate the MQTT broker password for a cross-tenant consumer service
(e.g. rfid-middleware's rfid-middleware-svc account).

Reuses MQTTSecurityBroker.provision_broad_read_consumer()
(apps.core.mqtt_security) - the same call whether this is the first time the
account is created or the Nth password rotation of an already-provisioned
one; the role/ACLs are only (re-)created if missing, so this never disrupts
an already-working subscriber beyond the password change itself. That method
grants read-only access to every non-system topic (not
provision_consumer()'s narrower ams/t/+/r/+ scope) and sets the role name
equal to the username - see its docstring for why.

Does not write the new password anywhere - it's printed to stdout for the
operator to copy into the consuming service's own environment (e.g.
rfid-middleware/.env's MQTT_PASSWORD). This command has no access to, and
should not write into, another service's environment file.
"""
import secrets

from django.core.management.base import BaseCommand, CommandError

from apps.core.mqtt_security import MQTTSecurityError
from apps.rfid.services.reader_mqtt_credential_service import get_mosquitto_broker

#: Matches ReaderMqttCredentialService's own password length
#: (apps/rfid/services/reader_mqtt_credential_service.py).
_PASSWORD_BYTES = 16


class Command(BaseCommand):
    help = "Generate/rotate the MQTT broker password for a cross-tenant consumer service (e.g. rfid-middleware)."

    def add_arguments(self, parser):
        parser.add_argument(
            "name",
            nargs="?",
            default="rfid-middleware",
            help="Consumer service identifier (default: rfid-middleware). Becomes '{name}-svc' as the broker username.",
        )

    def handle(self, *args, **options):
        name = options["name"]
        password = secrets.token_hex(_PASSWORD_BYTES)

        try:
            with get_mosquitto_broker() as broker:
                credential = broker.provision_broad_read_consumer(name, password=password)
        except MQTTSecurityError as exc:
            raise CommandError(f"Failed to provision/rotate MQTT consumer {name!r}: {exc}") from exc

        self.stdout.write(self.style.SUCCESS(f"MQTT consumer credential ready for {name!r}:"))
        self.stdout.write(f"  username: {credential.username}")
        self.stdout.write(f"  password: {credential.password}")
        self.stdout.write(f"  role:     {credential.role_name}")
        self.stdout.write(f"  topics:   {credential.topic_pattern}")
        self.stdout.write("")
        self.stdout.write(
            self.style.WARNING(
                f"Copy the password above into {name}'s own MQTT_PASSWORD env var "
                "(e.g. rfid-middleware/.env) - this command does not store it anywhere."
            )
        )
