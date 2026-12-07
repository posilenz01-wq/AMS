"""
MQTT broker credential provisioning for Reader devices.

Wraps apps.core.mqtt_security.MQTTSecurityBroker.provision_reader/
revoke_reader - the RFID-app-specific glue around that generic, broker-agnostic
package: where the tenant id and admin broker connection come from, how the
password is generated, and how the result gets persisted on Reader (that
package explicitly never persists credentials itself - see its README's
"What this package does not do (yet)").
"""
import logging
import secrets

from django.conf import settings

from apps.core.company_context import get_current_company_id
from apps.core.mqtt_security import BrokerConnectionError, MQTTSecurityBroker, MQTTSecurityError, get_broker

logger = logging.getLogger(__name__)

#: Length (bytes, before hex-encoding) of an auto-generated reader password -
#: matches mosquitto/scripts/provision-reader.sh's `openssl rand -hex 8`.
#: 8 bytes -> 16 hex chars.
_PASSWORD_BYTES = 8


class ReaderMqttCredentialError(Exception):
    """Raised when provisioning/revoking a Reader's MQTT broker credential fails."""


def get_mosquitto_broker() -> MQTTSecurityBroker:
    """
    Build a MosquittoDynSecBroker from Django settings. Shared by every
    caller in this app that needs to administer the broker -
    ReaderMqttCredentialService, adjust_inconsistency's tenant-group
    reconciliation step (ensure_tenant_mqtt_group below), and the
    rotate_mqtt_consumer_password/generate_creds_mqtt_consumer/
    setup_mqtt_healthcheck management commands - so all of them talk to the
    same broker the same way.

    Returns:
        An unconnected broker - use as a context manager (`with ...:`).

    Raises:
        BrokerConnectionError: MQTT_HOST/MQTT_ADMIN_USERNAME/MQTT_ADMIN_PASSWORD
            aren't configured. Re-raised as an MQTTSecurityError (instead of
            the broker's own ValueError) so every caller's existing
            `except MQTTSecurityError` handling reports it cleanly rather than
            it surfacing as an unhandled 500.
    """
    try:
        return get_broker(
            "mosquitto",
            {
                "host": settings.MQTT_HOST,
                "port": settings.MQTT_PORT,
                "admin_username": settings.MQTT_ADMIN_USERNAME,
                "admin_password": settings.MQTT_ADMIN_PASSWORD,
            },
        )
    except ValueError as exc:
        raise BrokerConnectionError(
            "MQTT broker admin credentials are not configured on the server "
            "(set MQTT_HOST, MQTT_ADMIN_USERNAME and MQTT_ADMIN_PASSWORD)."
        ) from exc


def ensure_tenant_mqtt_group(tenant_id: str) -> None:
    """
    Ensure the given tenant's MQTT broker group exists. Idempotent - safe to
    call on every reconciliation run.

    ReaderMqttCredentialService.generate_credentials() already calls
    broker.ensure_tenant_group() itself on every provision, so this is only
    needed as standalone pre-warming for tenants that existed before that
    feature (see apps.multi_tenancy.management.commands.adjust_inconsistency).
    Deliberately does *not* touch any client credential/password - only the
    group - so it's always safe to run without disrupting an already-working
    reader or the rfid-middleware consumer.

    Raises:
        MQTTSecurityError: the broker connection or command failed. Callers
            that treat this as best-effort (e.g. adjust_inconsistency) should
            catch and log rather than let it abort unrelated reconciliation.
    """
    with get_mosquitto_broker() as broker:
        broker.ensure_tenant_group(str(tenant_id))


class ReaderMqttCredentialService:
    """Provision/revoke a Reader's MQTT broker credential."""

    @staticmethod
    def generate_credentials(reader) -> "Reader":  # noqa: F821 - Reader imported lazily to avoid a circular import
        """
        Revoke any existing broker credential for this reader (read back from
        config["mqtt"]) and provision a fresh one (new random username,
        client_id, and password), then persist all three on `reader`.

        Always revokes-by-stored-username before re-provisioning, rather than
        rotating a password in place: MQTTSecurityBroker.provision_reader()
        generates a brand new username/client_id on every call (see its
        docstring) - there is no "existing client" to rotate a password on.
        The stored username from config["mqtt"] is the only way to find the
        previous credential to clean up; without revoking it first, each
        regenerate would leave the previous one live on the broker.

        Args:
            reader: The Reader instance to provision. Must already be saved
                    (reader.id must be set) and have a device_id.

        Returns:
            The same `reader` instance, with config["mqtt"] updated and saved.

        Raises:
            ReaderMqttCredentialError: tenant context is unavailable, or the
                broker rejected/couldn't complete the operation.
        """
        tenant_id = get_current_company_id()
        if not tenant_id:
            raise ReaderMqttCredentialError("No active tenant context; cannot provision MQTT credentials")
        if not reader.device_id:
            raise ReaderMqttCredentialError("Reader has no device_id; cannot provision MQTT credentials")

        existing = (reader.config or {}).get("mqtt") or {}
        old_username = existing.get("username")

        password = secrets.token_hex(_PASSWORD_BYTES)

        try:
            with get_mosquitto_broker() as broker:
                if old_username:
                    broker.revoke_reader(tenant_id, reader.device_id, old_username)
                credential = broker.provision_reader(
                    tenant_id=tenant_id,
                    device_id=reader.device_id,
                    password=password,
                )
        except MQTTSecurityError as exc:
            logger.exception(f"Failed to provision MQTT credentials for reader {reader.id}")
            raise ReaderMqttCredentialError(str(exc)) from exc

        # Stored in cleartext under config["mqtt"] (the existing generic
        # config JSONField), not a dedicated encrypted column - by request,
        # this doesn't go through apps.rfid.utils.encrypt_text. client_id is
        # persisted alongside username/password specifically so a future
        # revoke/regenerate can read it back - see MQTTSecurityBroker.
        # revoke_reader()'s docstring for why it can't be recomputed.
        reader.config = {
            **(reader.config or {}),
            "mqtt": {
                "client_id": credential.client_id,
                "username": credential.username,
                "password": credential.password,
            },
        }
        reader.save(update_fields=["config", "updated_at"])
        return reader

    @staticmethod
    def revoke_credentials(reader) -> "Reader":  # noqa: F821
        """
        Revoke this reader's broker credential (by the username stored in
        config["mqtt"]) without provisioning a new one, and clear that
        config["mqtt"] entry. Safe to call on a reader that was never
        provisioned or already revoked - it's a no-op in that case, since
        there's no stored username to revoke.
        """
        tenant_id = get_current_company_id()
        if not tenant_id:
            raise ReaderMqttCredentialError("No active tenant context; cannot revoke MQTT credentials")

        existing = (reader.config or {}).get("mqtt") or {}
        old_username = existing.get("username")

        if old_username:
            try:
                with get_mosquitto_broker() as broker:
                    broker.revoke_reader(tenant_id, reader.device_id, old_username)
            except MQTTSecurityError as exc:
                logger.exception(f"Failed to revoke MQTT credentials for reader {reader.id}")
                raise ReaderMqttCredentialError(str(exc)) from exc

        config = dict(reader.config or {})
        config.pop("mqtt", None)
        reader.config = config
        reader.save(update_fields=["config", "updated_at"])
        return reader
