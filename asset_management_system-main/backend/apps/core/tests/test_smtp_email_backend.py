"""
Tests for SMTPEmailBackend credential handling.

Cloud: username/password are mandatory (unchanged behaviour).
On-prem: username/password are optional, so customers can relay through an
unauthenticated SMTP server, but must be given together. From email stays
mandatory in both modes.

Fully mocked, no-DB: smtplib.SMTP is patched so no network connection is made.
"""
from unittest.mock import MagicMock, patch

import pytest
from django.test import override_settings

from apps.core.email_backends.smtp import SMTPEmailBackend

ONPREM = override_settings(INFRA_PROVIDER="onpremise")
CLOUD = override_settings(INFRA_PROVIDER="azure")


def _config(**overrides):
    return {
        "host": "smtp.example.com",
        "port": 25,
        "username": "",
        "password": "",
        "use_tls": False,
        "from_email": "noreply@example.com",
        "from_name": "",
        **overrides,
    }


@pytest.fixture
def smtp_conn():
    conn = MagicMock()
    conn.__enter__.return_value = conn
    with patch("apps.core.email_backends.smtp.smtplib.SMTP", return_value=conn):
        yield conn


# --- On-prem -----------------------------------------------------------------

@ONPREM
def test_onprem_blank_credentials_sends_without_login(smtp_conn):
    backend = SMTPEmailBackend(_config())

    assert backend.send("user@example.com", "Subject", "<p>Body</p>") is True
    smtp_conn.login.assert_not_called()
    smtp_conn.sendmail.assert_called_once()
    assert smtp_conn.sendmail.call_args.args[0] == "noreply@example.com"


@ONPREM
def test_onprem_blank_credentials_bulk_sends_without_login(smtp_conn):
    backend = SMTPEmailBackend(_config())

    results = backend.send_bulk([
        {"to": "a@example.com", "subject": "S1", "html_body": "<p>1</p>"},
        {"to": "b@example.com", "subject": "S2", "html_body": "<p>2</p>"},
    ])

    assert results == [True, True]
    smtp_conn.login.assert_not_called()
    assert smtp_conn.sendmail.call_count == 2


@ONPREM
def test_onprem_with_credentials_logs_in(smtp_conn):
    backend = SMTPEmailBackend(_config(username="relay-user", password="relay-pass"))

    assert backend.send("user@example.com", "Subject", "<p>Body</p>") is True
    smtp_conn.login.assert_called_once_with("relay-user", "relay-pass")


@ONPREM
@pytest.mark.parametrize("credentials", [
    {"username": "relay-user", "password": ""},
    {"username": "", "password": "relay-pass"},
])
def test_onprem_only_one_credential_is_rejected(credentials):
    with pytest.raises(ValueError, match="both username and password"):
        SMTPEmailBackend(_config(**credentials))


@ONPREM
def test_onprem_from_email_still_required():
    with pytest.raises(ValueError, match="from_email"):
        SMTPEmailBackend(_config(from_email=""))


@ONPREM
def test_onprem_whitespace_only_credentials_send_without_login(smtp_conn):
    backend = SMTPEmailBackend(_config(username="   ", password="  "))

    assert backend.send("user@example.com", "Subject", "<p>Body</p>") is True
    smtp_conn.login.assert_not_called()


@ONPREM
@pytest.mark.parametrize("credentials", [
    {"username": "   ", "password": "relay-pass"},
    {"username": "relay-user", "password": "   "},
])
def test_onprem_whitespace_only_credential_does_not_pair(credentials):
    with pytest.raises(ValueError, match="both username and password"):
        SMTPEmailBackend(_config(**credentials))


@ONPREM
@pytest.mark.parametrize("field", ["host", "from_email"])
def test_onprem_whitespace_only_required_field_is_missing(field):
    with pytest.raises(ValueError, match=field):
        SMTPEmailBackend(_config(**{field: "   "}))


@ONPREM
def test_username_and_host_are_trimmed_but_password_is_used_as_is(smtp_conn):
    with patch("apps.core.email_backends.smtp.smtplib.SMTP", return_value=smtp_conn) as smtp_cls:
        backend = SMTPEmailBackend(_config(host=" smtp.example.com ", username=" relay-user ",
                                           password=" pass "))
        backend.send("user@example.com", "Subject", "<p>Body</p>")

    assert smtp_cls.call_args.args[0] == "smtp.example.com"
    smtp_conn.login.assert_called_once_with("relay-user", " pass ")


@ONPREM
def test_onprem_tls_still_applied_without_login(smtp_conn):
    backend = SMTPEmailBackend(_config(use_tls=True))

    backend.send("user@example.com", "Subject", "<p>Body</p>")

    smtp_conn.starttls.assert_called_once()
    smtp_conn.login.assert_not_called()


# --- Cloud (unchanged) -------------------------------------------------------

@CLOUD
def test_cloud_blank_credentials_are_rejected():
    with pytest.raises(ValueError, match=r"\['username', 'password'\]"):
        SMTPEmailBackend(_config())


@CLOUD
def test_cloud_whitespace_only_credentials_are_rejected():
    with pytest.raises(ValueError, match=r"\['username', 'password'\]"):
        SMTPEmailBackend(_config(username="  ", password="   "))


@CLOUD
def test_cloud_with_credentials_logs_in(smtp_conn):
    backend = SMTPEmailBackend(_config(username="user", password="pass"))

    assert backend.send("user@example.com", "Subject", "<p>Body</p>") is True
    smtp_conn.login.assert_called_once_with("user", "pass")


@pytest.mark.parametrize("infra_provider, expected", [
    ("onpremise", ["host", "port", "from_email"]),
    ("azure", ["host", "port", "username", "password", "from_email"]),
])
def test_required_keys_per_mode(infra_provider, expected):
    with override_settings(INFRA_PROVIDER=infra_provider):
        assert SMTPEmailBackend.required_keys() == expected
