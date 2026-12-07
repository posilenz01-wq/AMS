"""
Tests for the SMTP save API checks in SMTPConfigView:
  - _normalized: text fields are trimmed; a whitespace-only password counts as blank.
  - _validation_error: the merged (stored + update) config must be one the SMTP
    backend can send with, in both modes. Cloud: username and password are
    required. On-prem: they are optional but must be given together.
    Whitespace-only values count as blank.

Fully mocked, no-DB: EmailConfigService.get_smtp_config is patched.
"""
from unittest.mock import patch

import pytest
from django.test import override_settings

from apps.multi_tenancy.views_email_config import SMTPConfigView

BASE = {"host": "smtp.example.com", "port": 25, "from_email": "noreply@example.com",
        "from_name": "", "use_tls": False}
STORED_WITH_AUTH = {**BASE, "username": "user", "password": "secret"}
STORED_NO_AUTH = {**BASE, "username": "", "password": ""}
STORED_EMPTY = {"host": "", "port": 587, "username": "", "password": "", "from_email": "",
                "from_name": "", "use_tls": True}


def _error(stored, data):
    with patch(
        "apps.multi_tenancy.views_email_config.EmailConfigService.get_smtp_config",
        return_value=stored,
    ):
        return SMTPConfigView._validation_error(SMTPConfigView._normalized(data))


# --- normalisation -------------------------------------------------------------

def test_text_fields_are_trimmed_and_password_kept_as_typed():
    clean = SMTPConfigView._normalized({
        "host": "  smtp.example.com ", "username": " relay-user ", "from_email": " a@b.c ",
        "from_name": "  AMS ", "password": " pass with spaces ", "port": 25, "use_tls": False,
    })
    assert clean == {
        "host": "smtp.example.com", "username": "relay-user", "from_email": "a@b.c",
        "from_name": "AMS", "password": " pass with spaces ", "port": 25, "use_tls": False,
    }


def test_whitespace_only_password_counts_as_blank():
    assert SMTPConfigView._normalized({"password": "   "}) == {"password": ""}


# --- On-prem -----------------------------------------------------------------

@override_settings(INFRA_PROVIDER="onpremise")
@pytest.mark.parametrize("stored, data", [
    # Switch from authenticated to unauthenticated: clear both.
    (STORED_WITH_AUTH, {"username": "", "password": ""}),
    # Unrelated edit; masked password omitted from the payload.
    (STORED_WITH_AUTH, {"host": "relay.internal"}),
    # Username changed; masked password omitted — stored password still pairs.
    (STORED_WITH_AUTH, {"username": "other-user"}),
    # Unauthenticated config saved as-is.
    (STORED_NO_AUTH, {"host": "relay.internal", "username": "", "password": ""}),
    # Switch from unauthenticated to authenticated.
    (STORED_NO_AUTH, {"username": "user", "password": "secret"}),
    # Whitespace-only username and password are both blank: unauthenticated.
    (STORED_NO_AUTH, {"username": "   ", "password": "  "}),
    # First save on a fresh install, no login.
    (STORED_EMPTY, {**BASE, "username": "", "password": ""}),
])
def test_onprem_valid_combinations(stored, data):
    assert _error(stored, data) is None


@override_settings(INFRA_PROVIDER="onpremise")
@pytest.mark.parametrize("stored, data", [
    # Username cleared but stored password left in place.
    (STORED_WITH_AUTH, {"username": ""}),
    # Password cleared but username kept.
    (STORED_WITH_AUTH, {"password": ""}),
    # Username added without a password.
    (STORED_NO_AUTH, {"username": "user"}),
    # Password added without a username.
    (STORED_NO_AUTH, {"password": "secret"}),
    # Whitespace-only username does not pair with a real password.
    (STORED_NO_AUTH, {"username": "   ", "password": "secret"}),
    # Whitespace-only password does not pair with a real username.
    (STORED_NO_AUTH, {"username": "user", "password": "   "}),
    (STORED_WITH_AUTH, {"username": "  "}),
])
def test_onprem_unpaired_credentials_rejected(stored, data):
    assert "both be provided" in _error(stored, data)


@override_settings(INFRA_PROVIDER="onpremise")
@pytest.mark.parametrize("stored, data, label", [
    (STORED_NO_AUTH, {"host": "   "}, "SMTP Host"),
    (STORED_NO_AUTH, {"from_email": ""}, "From Email"),
    (STORED_EMPTY, {"username": "", "password": ""}, "SMTP Host, From Email"),
])
def test_onprem_required_fields_still_enforced(stored, data, label):
    assert _error(stored, data) == f"Required SMTP fields are missing: {label}."


# --- Cloud ---------------------------------------------------------------------

@override_settings(INFRA_PROVIDER="azure")
@pytest.mark.parametrize("stored, data, label", [
    # Cloud relied on the form only; the API now refuses blank credentials too.
    (STORED_WITH_AUTH, {"username": ""}, "Username"),
    (STORED_WITH_AUTH, {"password": "   "}, "Password"),
    (STORED_WITH_AUTH, {"username": "  ", "password": ""}, "Username, Password"),
    (STORED_EMPTY, {**BASE}, "Username, Password"),
    (STORED_WITH_AUTH, {"host": ""}, "SMTP Host"),
])
def test_cloud_blank_required_fields_rejected(stored, data, label):
    assert _error(stored, data) == f"Required SMTP fields are missing: {label}."


@override_settings(INFRA_PROVIDER="azure")
@pytest.mark.parametrize("stored, data", [
    (STORED_WITH_AUTH, {"host": "relay.internal"}),
    # Masked password omitted from the payload: the stored one is used.
    (STORED_WITH_AUTH, {"username": "other-user"}),
    (STORED_EMPTY, {**BASE, "username": "user", "password": "secret"}),
])
def test_cloud_valid_config_accepted(stored, data):
    assert _error(stored, data) is None
