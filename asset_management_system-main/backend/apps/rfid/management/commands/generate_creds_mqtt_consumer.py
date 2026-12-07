"""
Generate/rotate MQTT broker credentials for the rfid-middleware consumer
service - a hardcoded-name twin of rotate_mqtt_consumer_password.

That command takes an optional `name` argument (defaulting to
"rfid-middleware", but overridable to target any consumer service). This one
takes none: the target is always "rfid-middleware", enforced - there is no
way to invoke this command against a different consumer, by design. Use this
one as the safe, typo-proof entry point for rfid-middleware specifically;
use rotate_mqtt_consumer_password when a consumer other than rfid-middleware
needs the same treatment.

Otherwise identical: reuses MQTTSecurityBroker.provision_broad_read_consumer()
(apps.core.mqtt_security) - the same call whether this is the first time the
account is created or the Nth password rotation of an already-provisioned
one; the role/ACLs are only (re-)created if missing, so this never disrupts
an already-working subscriber beyond the password change itself. Does not
write the new password anywhere - it's printed to stdout for the operator to
copy into rfid-middleware's own MQTT_PASSWORD env var.
"""
import secrets

from django.core.management.base import BaseCommand, CommandError

from apps.core.mqtt_security import MQTTSecurityError
from apps.rfid.services.reader_mqtt_credential_service import get_mosquitto_broker

#: Enforced, not configurable - see module docstring for why.
_CONSUMER_NAME = "rfid-middleware"

#: Matches ReaderMqttCredentialService's own password length
#: (apps/rfid/services/reader_mqtt_credential_service.py).
_PASSWORD_BYTES = 16


class Command(BaseCommand):
    help = "Generate/rotate the MQTT broker credentials for the rfid-middleware consumer service (rfid-middleware-svc)."

    def handle(self, *args, **options):
        password = secrets.token_hex(_PASSWORD_BYTES)

        try:
            with get_mosquitto_broker() as broker:
                credential = broker.provision_broad_read_consumer(_CONSUMER_NAME, password=password)
        except MQTTSecurityError as exc:
            raise CommandError(f"Failed to provision/rotate MQTT consumer {_CONSUMER_NAME!r}: {exc}") from exc

        self.stdout.write(self.style.SUCCESS(f"MQTT consumer credential ready for {_CONSUMER_NAME!r}:"))
        self.stdout.write(f"  username: {credential.username}")
        self.stdout.write(f"  password: {credential.password}")
        self.stdout.write(f"  role:     {credential.role_name}")
        self.stdout.write(f"  topics:   {credential.topic_pattern}")
        self.stdout.write("")
        self.stdout.write(
            self.style.WARNING(
                "Copy the password above into rfid-middleware's own MQTT_PASSWORD env var "
                "(rfid-middleware/.env) - this command does not store it anywhere."
            )
        )
