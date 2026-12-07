"""
Tests for the mobile (requesting-client: mobile) reader list response.

ReaderViewSet.list swaps ReaderSerializer for ReaderMobileListSerializer when
the mobile header is present; mqtt_config must survive that swap so the
mobile app gets the same broker/topic config the web Readers screen shows.

Calls the view directly via APIRequestFactory (not self.client) so this
stays independent of TenantMiddleware's JWT org lookup and the full URLconf,
the same approach test_tenant_database_harness.py takes.
"""

from unittest.mock import patch

import pytest
from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test - run with --ds=settings.test",
        allow_module_level=True,
    )

from apps.company.models import Company  # noqa: E402
from apps.core.company_context import company_context  # noqa: E402
from apps.multi_tenancy.testing import TEST_TENANT_ID, TenantAPITestCase  # noqa: E402
from apps.rfid.models import Reader  # noqa: E402
from apps.rfid.views import ReaderViewSet  # noqa: E402
from apps.users.models import User  # noqa: E402


@patch.object(ReaderViewSet, "permission_classes", [AllowAny])
class ReaderMobileListTests(TenantAPITestCase):

    def setUp(self):
        super().setUp()
        # Company id doubles as the tenant id (set_current_company_id sets
        # both), so it must match the registered test tenant database.
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Test Company")
        self.reader = Reader.objects.create(
            name="Mobile Reader",
            device_id="MOB-001",
            reader_type="entry",
            company=self.company,
        )
        self.user = User.objects.create_user(
            email="mobile@example.com",
            password="testpassword",
            first_name="Mobile",
            last_name="User",
        )
        self.view = ReaderViewSet.as_view({"get": "list"})

    def _list(self, **headers):
        request = APIRequestFactory().get(
            "/api/v1/rfid/readers/", {"page": 1, "page_size": 50, "cf": "true"}, **headers
        )
        force_authenticate(request, user=self.user)
        with company_context(str(self.company.id)):
            return self.view(request)

    def _only_result(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        return response.data["results"][0]

    def test_mobile_list_returns_mqtt_config(self):
        result = self._only_result(self._list(HTTP_REQUESTING_CLIENT="mobile"))

        mqtt_config = result["mqtt_config"]
        self.assertEqual(
            set(mqtt_config),
            {
                "hostname", "port", "client_id", "username", "password",
                "publish_topic", "subscription_topic", "keep_alive",
            },
        )
        self.assertEqual(mqtt_config["keep_alive"], 30)
        self.assertEqual(
            mqtt_config["publish_topic"], f"ams/t/{self.company.id}/r/{self.reader.device_id}"
        )
        self.assertEqual(mqtt_config["subscription_topic"], f"{mqtt_config['publish_topic']}/ry")

    def test_mobile_list_keeps_its_slim_field_set(self):
        result = self._only_result(self._list(HTTP_REQUESTING_CLIENT="mobile"))

        self.assertEqual(
            set(result),
            {"id", "name", "device_id", "reader_type", "reader_type_display", "location_detail", "mqtt_config"},
        )

    def test_mobile_short_view_omits_mqtt_config(self):
        result = self._only_result(self._list(HTTP_REQUESTING_CLIENT="mobile", HTTP_VIEW="short"))

        self.assertNotIn("mqtt_config", result)

    def test_mobile_and_web_mqtt_config_match(self):
        mobile = self._only_result(self._list(HTTP_REQUESTING_CLIENT="mobile"))
        web = self._only_result(self._list())

        self.assertEqual(mobile["mqtt_config"], web["mqtt_config"])
