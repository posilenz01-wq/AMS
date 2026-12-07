"""
Provision the MQTT healthcheck path docker-compose.admin.yml's mosquitto
healthcheck uses - both the authenticated account and the (optional)
anonymous fallback.

Ensures healthcheck-role exists (subscribeLiteral $SYS/broker/uptime only),
then:

1. Authenticated path: creates (or resets the password on) a "healthcheck"
   client with a fixed password, also "healthcheck", and assigns it
   healthcheck-role. This is the account docker-compose.admin.yml's
   healthcheck test command hardcodes directly - a predictable credential is
   an acceptable tradeoff here because this role can only ever read the
   broker's own uptime value, nothing else. mosquitto/scripts/
   bootstrap-dynsec.sh's Phase B already provisions this same account; this
   command does it too so it's a complete, standalone way to (re-)provision
   the healthcheck path without needing Phase B to have run - safe to run
   either or both, since both are idempotent and agree on the same fixed
   credential.

2. Anonymous path (optional): attaches healthcheck-role to dynsec's
   "unauthenticated" group - the group its "anonymousGroup" setting already
   points at in this broker's dynamic-security.json, so its roles apply to
   any client that connects without a username/password. Also removes the
   "client" role from that group if present: it's Mosquitto's own default
   example role (ships with `dynsec init`), granting full read/write on "#".
   Left in place, it would hand full read/write to every anonymous
   connection - not just $SYS/broker/uptime - the moment anonymous access is
   actually enabled (see below). Removing it is what actually makes this
   "read-only access to $SYS/broker/uptime", not "read-only access to
   $SYS/broker/uptime, plus a latent full-access grant nobody meant to keep".

IMPORTANT - step 2 does NOT enable anonymous access by itself:
mosquitto.conf's `allow_anonymous false` rejects unauthenticated connections
at the listener before dynsec is ever consulted, and this command has no way
to edit that file or restart the broker container. Until allow_anonymous is
manually set to true (mosquitto/config/mosquitto.conf) and the broker is
restarted, the "unauthenticated" group's roles have no effect at all - the
authenticated "healthcheck" account this command also provisions in step 1
is unaffected by that and works regardless.
"""
from django.core.management.base import BaseCommand, CommandError

from apps.core.mqtt_security import ACLRule, ACLType, MQTTSecurityError
from apps.rfid.services.reader_mqtt_credential_service import get_mosquitto_broker

_ROLE_NAME = "healthcheck-role"
_TOPIC = "$SYS/broker/uptime"
_USERNAME = "healthcheck"
_PASSWORD = "healthcheck"
_ANONYMOUS_GROUP = "unauthenticated"
_DEFAULT_ROLE_TO_REMOVE = "client"


class Command(BaseCommand):
    help = (
        "Provision the MQTT healthcheck path: the fixed-credential 'healthcheck' user "
        "docker-compose.admin.yml's healthcheck uses, plus (optionally, until "
        "allow_anonymous is manually enabled) the same access for anonymous connections "
        "via dynsec's 'unauthenticated' group. See this command's module docstring."
    )

    def handle(self, *args, **options):
        try:
            with get_mosquitto_broker() as broker:
                if not broker.role_exists(_ROLE_NAME):
                    broker.create_role(_ROLE_NAME)
                    broker.add_role_acl(_ROLE_NAME, ACLRule(ACLType.SUBSCRIBE_LITERAL, _TOPIC, allow=True))

                if not broker.client_exists(_USERNAME):
                    broker.create_client(_USERNAME, _PASSWORD)
                else:
                    broker.set_client_password(_USERNAME, _PASSWORD)
                broker.assign_role_to_client(_USERNAME, _ROLE_NAME)

                if not broker.group_exists(_ANONYMOUS_GROUP):
                    raise CommandError(
                        f"dynsec group {_ANONYMOUS_GROUP!r} does not exist on this broker - "
                        "expected it to already exist (created by `dynsec init`, see "
                        "mosquitto/scripts/bootstrap-dynsec.sh Phase A). Nothing changed."
                    )

                broker.remove_role_from_group(_ANONYMOUS_GROUP, _DEFAULT_ROLE_TO_REMOVE)
                broker.add_role_to_group(_ANONYMOUS_GROUP, _ROLE_NAME)
        except MQTTSecurityError as exc:
            raise CommandError(f"Failed to set up MQTT healthcheck access: {exc}") from exc

        self.stdout.write(self.style.SUCCESS(f"Authenticated user {_USERNAME!r} provisioned:"))
        self.stdout.write(f"  username: {_USERNAME}")
        self.stdout.write(f"  password: {_PASSWORD}  (fixed, matches docker-compose.admin.yml's healthcheck)")
        self.stdout.write(f"  role:     {_ROLE_NAME} - subscribeLiteral {_TOPIC} only")
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"'{_ANONYMOUS_GROUP}' group is now scoped to:"))
        self.stdout.write(f"  {_ROLE_NAME} - subscribeLiteral {_TOPIC} only")
        self.stdout.write(f"  (removed '{_DEFAULT_ROLE_TO_REMOVE}' - Mosquitto's default full-access role, if it was present)")
        self.stdout.write("")
        self.stdout.write(
            self.style.WARNING(
                "The 'unauthenticated' group scoping alone does NOT enable anonymous "
                "healthcheck access. mosquitto.conf still has allow_anonymous false, which "
                "rejects unauthenticated connections before dynsec is ever consulted. To "
                "actually use that path: set allow_anonymous true in "
                "mosquitto/config/mosquitto.conf and restart the mosquitto container - this "
                "command cannot do either of those for you. The authenticated 'healthcheck' "
                "user above is unaffected and works right now."
            )
        )
