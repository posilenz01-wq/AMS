"""
API view tests for the custom_forms app.
"""

from unittest.mock import patch

import pytest
from django.contrib.contenttypes.models import ContentType
from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.custom_forms.models import (
    CFFieldType,
    CustomFieldDefinition,
    CustomSection,
    ListMaster,
    RenderType,
)
from apps.custom_forms.views import ListMasterViewSet
from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.testing import TEST_TENANT_DB_ALIAS, TEST_TENANT_ID


@pytest.fixture(autouse=True)
def _active_test_tenant():
    """Re-activate the test tenant: other test modules' teardown (clear_current_company_id)
    also drops the session-wide tenant id, which would break DB routing here."""
    with tenant_context(TEST_TENANT_ID):
        yield


@pytest.fixture
def company_ctx(db):
    from apps.company.models import Company

    # Not using set/clear_current_company_id: clearing also drops the
    # session-wide test tenant id, breaking every later test's DB routing.
    return Company.objects.get_or_create(
        id=TEST_TENANT_ID, defaults={"name": "Test Company"}
    )[0]


@pytest.fixture
def list_master(company_ctx):
    return ListMaster.objects.create(company=company_ctx, name="Test-LM")


@pytest.fixture
def choices_field(company_ctx, list_master):
    from apps.assets.models import Asset

    asset_ct = ContentType.objects.get_for_model(Asset)
    section = CustomSection.objects.create(
        company=company_ctx, content_type=asset_ct, name="Asset Details", order=0
    )
    return CustomFieldDefinition.objects.create(
        company=company_ctx,
        section=section,
        content_type=asset_ct,
        slug="priority",
        label="Priority",
        field_type=CFFieldType.CHOICES,
        render_type=RenderType.SINGLE_SELECT,
        list_master=list_master,
        order=0,
    )


def _delete_list_master(user, list_master_id):
    """Call ListMasterViewSet.destroy directly, bypassing RBAC (not under test here)."""
    request = APIRequestFactory().delete(f"/custom-forms/list-masters/{list_master_id}/")
    force_authenticate(request, user=user)
    view = ListMasterViewSet.as_view({"delete": "destroy"})
    with patch.object(ListMasterViewSet, "permission_classes", []):
        return view(request, pk=str(list_master_id))


@pytest.mark.django_db(databases=["default", TEST_TENANT_DB_ALIAS])
class TestListMasterDestroy:
    """VAMSG-1770: deleting a List Master used by a custom field leaked a raw DB error."""

    def test_delete_unused_list_master_succeeds(self, admin_user, list_master):
        response = _delete_list_master(admin_user, list_master.id)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not ListMaster.objects.filter(id=list_master.id).exists()

    def test_delete_blocked_when_used_by_custom_field(self, admin_user, list_master, choices_field):
        response = _delete_list_master(admin_user, list_master.id)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        message = response.data["non_field_errors"][0]
        assert message == (
            "Cannot delete 'Test-LM': it is used by field(s): Priority (Asset). "
            "Remove it from these fields first."
        )
        # No raw DB error details leaked to the client.
        assert "traceback" not in response.data
        assert "Database constraint violated" not in str(response.data)
        assert ListMaster.objects.filter(id=list_master.id).exists()

    def test_protected_error_during_delete_returns_friendly_message(
        self, admin_user, company_ctx, choices_field
    ):
        """A field linked after the pre-check must still not surface a raw IntegrityError."""
        unused = ListMaster.objects.create(company=company_ctx, name="Unused-LM")
        protected = ProtectedError("raw db detail", {choices_field})
        with patch.object(ListMasterViewSet, "perform_destroy", side_effect=protected):
            response = _delete_list_master(admin_user, unused.id)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        message = response.data["non_field_errors"][0]
        assert message.startswith("Cannot delete 'Unused-LM':")
        assert "Priority (Asset)" in message
        assert "raw db detail" not in str(response.data)
        assert "traceback" not in response.data
