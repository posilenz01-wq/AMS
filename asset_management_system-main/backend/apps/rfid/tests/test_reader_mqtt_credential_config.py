"""
Tests for MQTT admin-credential misconfiguration handling.

When MQTT_ADMIN_USERNAME/MQTT_ADMIN_PASSWORD are blank (e.g. the deploy
wrote an empty mqtt-admin-secret), MosquittoDynSecBroker raises ValueError
from its config validation. get_mosquitto_broker() must turn that into an
MQTTSecurityError so the mqtt-credentials endpoint answers with a clean 502
instead of an unhandled 500 carrying a traceback.

No database access: readers are stand-ins and ReaderViewSet.get_object is
patched, so this runs under any settings module.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.core.company_context import company_context
from apps.core.mqtt_security import BrokerConnectionError
from apps.rfid.services.reader_mqtt_credential_service import (
    ReaderMqttCredentialError,
    ReaderMqttCredentialService,
    get_mosquitto_broker,
)
from apps.rfid.views import ReaderViewSet

TENANT_ID = "c98a79c3-da7c-4dec-aa20-599ed3ae5fff"
NOT_CONFIGURED = "MQTT broker admin credentials are not configured"

blank_admin_credentials = override_settings(MQTT_ADMIN_USERNAME="", MQTT_ADMIN_PASSWORD="")


def _reader(**config):
    reader = SimpleNamespace(id="reader-1", device_id="dev1", config=config)
    reader.save = MagicMock()
    return reader


@override_settings(MQTT_HOST="mqtt.example.com", MQTT_PORT=1883)
class GetMosquittoBrokerTests(SimpleTestCase):

    @blank_admin_credentials
    def test_blank_admin_credentials_raise_broker_connection_error(self):
        with self.assertRaisesMessage(BrokerConnectionError, NOT_CONFIGURED) as ctx:
            get_mosquitto_broker()
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    @override_settings(MQTT_ADMIN_USERNAME="admin", MQTT_ADMIN_PASSWORD="")
    def test_one_blank_admin_credential_is_enough_to_fail(self):
        with self.assertRaisesMessage(BrokerConnectionError, NOT_CONFIGURED):
            get_mosquitto_broker()

    @override_settings(MQTT_ADMIN_USERNAME="admin", MQTT_ADMIN_PASSWORD="secret")
    def test_configured_admin_credentials_build_broker(self):
        broker = get_mosquitto_broker()
        self.assertEqual(broker.initial_config["host"], "mqtt.example.com")
        self.assertEqual(broker.initial_config["admin_username"], "admin")
        self.assertEqual(broker.initial_config["admin_password"], "secret")


@override_settings(MQTT_HOST="mqtt.example.com", MQTT_PORT=1883)
@blank_admin_credentials
class CredentialServiceMisconfiguredTests(SimpleTestCase):

    def test_generate_raises_credential_error_and_leaves_reader_untouched(self):
        reader = _reader(mqtt={"username": "old-user", "client_id": "old-client", "password": "old-pw"})

        with company_context(TENANT_ID):
            with self.assertRaisesMessage(ReaderMqttCredentialError, NOT_CONFIGURED):
                ReaderMqttCredentialService.generate_credentials(reader)

        reader.save.assert_not_called()
        self.assertEqual(reader.config["mqtt"]["username"], "old-user")

    def test_revoke_raises_credential_error_and_keeps_stored_credential(self):
        reader = _reader(mqtt={"username": "old-user", "client_id": "old-client", "password": "old-pw"})

        with company_context(TENANT_ID):
            with self.assertRaisesMessage(ReaderMqttCredentialError, NOT_CONFIGURED):
                ReaderMqttCredentialService.revoke_credentials(reader)

        reader.save.assert_not_called()
        self.assertIn("mqtt", reader.config)


@override_settings(MQTT_HOST="mqtt.example.com", MQTT_PORT=1883)
@blank_admin_credentials
@patch.object(ReaderViewSet, "permission_classes", [AllowAny])
class MqttCredentialsEndpointTests(SimpleTestCase):

    def _post(self, reader):
        request = APIRequestFactory().post(f"/api/v1/rfid/readers/{reader.id}/mqtt-credentials/")
        force_authenticate(request, user=SimpleNamespace(pk=1, is_authenticated=True, is_active=True))
        view = ReaderViewSet.as_view({"post": "mqtt_credentials"})
        with patch.object(ReaderViewSet, "get_object", return_value=reader), company_context(TENANT_ID):
            return view(request, pk=reader.id)

    def test_returns_502_with_clear_detail_instead_of_500(self):
        response = self._post(_reader())

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn(NOT_CONFIGURED, response.data["detail"])
        self.assertNotIn("traceback", response.data)
        self.assertNotIn("error_type", response.data)
