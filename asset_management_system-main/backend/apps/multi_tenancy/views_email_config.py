import logging

from django.conf import settings
from django.http import HttpResponseRedirect
from rest_framework import status
from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions.role_permissions import IsSuperAdminUser
from apps.multi_tenancy.services.email_config_service import (
    EmailConfigService,
    VALID_PROVIDERS,
    SMTP_KEYS,
    MAILCHIMP_KEYS,
    SENDGRID_KEYS,
    SMTP_OAUTH2_MICROSOFT_KEYS,
    MICROSOFT_GRAPH_KEYS,
)
from apps.core.email_backends.manager import MailManager
from apps.core.email_backends.smtp import SMTPEmailBackend, has_value

logger = logging.getLogger(__name__)

SMTP_FIELD_LABELS = {
    "host": "SMTP Host",
    "port": "Port",
    "username": "Username",
    "password": "Password",
    "from_email": "From Email",
}


class EmailProviderSelectView(APIView):
    """GET active provider / POST to switch provider."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        provider = EmailConfigService.get_active_provider()
        return Response({"active_provider": provider})

    def post(self, request):
        provider = request.data.get("provider", "").upper()
        if provider not in VALID_PROVIDERS:
            return Response(
                {"error": f"Invalid provider. Choose from {VALID_PROVIDERS}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        EmailConfigService.set_active_provider(provider, admin_user=request.user)
        return Response({"active_provider": provider})


class SMTPConfigView(APIView):
    """GET current SMTP config (password masked) / PUT to update."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_smtp_config_masked())

    def put(self, request):
        data = request.data
        unknown = set(data.keys()) - set(SMTP_KEYS)
        if unknown:
            return Response(
                {"error": f"Unknown SMTP fields: {sorted(unknown)}. Allowed: {SMTP_KEYS}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not data:
            return Response(
                {"error": "No fields provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = self._normalized(data)
        validation_error = self._validation_error(data)
        if validation_error:
            return Response({"error": validation_error}, status=status.HTTP_400_BAD_REQUEST)
        EmailConfigService.set_smtp_config(data, admin_user=request.user)
        return Response(EmailConfigService.get_smtp_config_masked())

    # Saved without surrounding whitespace. The password is kept exactly as
    # typed (spaces can be part of a password) unless it is whitespace-only,
    # which counts as blank.
    TRIMMED_FIELDS = ("host", "username", "from_email", "from_name")

    @classmethod
    def _normalized(cls, data) -> dict:
        clean = {key: data.get(key) for key in data.keys()}
        for key in cls.TRIMMED_FIELDS:
            if isinstance(clean.get(key), str):
                clean[key] = clean[key].strip()
        if isinstance(clean.get("password"), str) and not clean["password"].strip():
            clean["password"] = ""
        return clean

    @staticmethod
    def _validation_error(data) -> str | None:
        """
        Reject a config the SMTP backend could not send with, in both modes:
          - required fields (Cloud: including username and password);
          - On-prem: username/password are optional but must be set together.
        Checked against the saved config merged with the update, because the
        admin form omits the password when it is left masked. Whitespace-only
        values count as blank.
        """
        merged = {**EmailConfigService.get_smtp_config(), **data}
        missing = [k for k in SMTPEmailBackend.required_keys() if not has_value(merged.get(k))]
        if missing:
            labels = ", ".join(SMTP_FIELD_LABELS.get(k, k) for k in missing)
            return f"Required SMTP fields are missing: {labels}."
        if has_value(merged.get("username")) != has_value(merged.get("password")):
            return (
                "Username and password must both be provided, or both left blank "
                "for an SMTP server that does not require login."
            )
        return None


class MailchimpConfigView(APIView):
    """GET current Mailchimp config (api_key masked) / PUT to update."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_mailchimp_config_masked())

    def put(self, request):
        data = request.data
        unknown = set(data.keys()) - set(MAILCHIMP_KEYS)
        if unknown:
            return Response(
                {"error": f"Unknown Mailchimp fields: {sorted(unknown)}. Allowed: {MAILCHIMP_KEYS}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not data:
            return Response(
                {"error": "No fields provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        EmailConfigService.set_mailchimp_config(data, admin_user=request.user)
        return Response(EmailConfigService.get_mailchimp_config_masked())


class SendGridConfigView(APIView):
    """GET current SendGrid config (api_key masked) / PUT to update."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_sendgrid_config_masked())

    def put(self, request):
        data = request.data
        unknown = set(data.keys()) - set(SENDGRID_KEYS)
        if unknown:
            return Response(
                {"error": f"Unknown SendGrid fields: {sorted(unknown)}. Allowed: {SENDGRID_KEYS}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not data:
            return Response(
                {"error": "No fields provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        EmailConfigService.set_sendgrid_config(data, admin_user=request.user)
        return Response(EmailConfigService.get_sendgrid_config_masked())


class EmailConfigTestView(APIView):
    """POST to send a test email via the currently active provider."""

    permission_classes = [IsSuperAdminUser]

    def post(self, request):
        to = request.data.get("to")
        if not to:
            return Response(
                {"error": "'to' email address is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        provider = EmailConfigService.get_active_provider()
        if not provider:
            return Response(
                {"error": "No active email provider configured."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            success = MailManager.send(
                to=to,
                subject="AMS Email Configuration Test",
                html_body=(
                    "<h3>Test Email</h3>"
                    "<p>This is a test email from the AMS admin portal.</p>"
                    f"<p>Active provider: <strong>{provider}</strong></p>"
                ),
                text_body=(
                    "Test Email\n\n"
                    "This is a test email from the AMS admin portal.\n"
                    f"Active provider: {provider}"
                ),
            )
        except Exception as exc:
            logger.exception("Email config test failed")
            return Response(
                {"error": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if success:
            return Response({"detail": f"Test email sent to {to} via {provider}."})
        return Response(
            {"error": f"Test email delivery failed via {provider}. Check provider credentials."},
            status=status.HTTP_502_BAD_GATEWAY,
        )


# ---------------------------------------------------------------------------
# SMTP OAuth2 Microsoft
# ---------------------------------------------------------------------------

class SmtpOAuth2MicrosoftConfigView(APIView):
    """GET current config (sensitive fields masked) / PUT to update."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_smtp_oauth2_microsoft_config_masked())

    def put(self, request):
        data = request.data
        unknown = set(data.keys()) - set(SMTP_OAUTH2_MICROSOFT_KEYS)
        if unknown:
            return Response(
                {"error": f"Unknown fields: {sorted(unknown)}. Allowed: {SMTP_OAUTH2_MICROSOFT_KEYS}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not data:
            return Response({"error": "No fields provided."}, status=status.HTTP_400_BAD_REQUEST)
        EmailConfigService.set_smtp_oauth2_microsoft_config(data, admin_user=request.user)
        return Response(EmailConfigService.get_smtp_oauth2_microsoft_config_masked())


class SmtpOAuth2MicrosoftStatusView(APIView):
    """GET connection status — whether a refresh token is stored."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_smtp_oauth2_microsoft_status())


class SmtpOAuth2MicrosoftAuthUrlView(APIView):
    """GET the Microsoft OAuth2 authorization URL for the admin to open."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        from urllib.parse import urlencode

        cfg = EmailConfigService.get_smtp_oauth2_microsoft_config()
        client_id = cfg.get("client_id")
        tenant_id = cfg.get("tenant_id")
        redirect_uri = cfg.get("redirect_uri")

        if not all([client_id, tenant_id, redirect_uri]):
            return Response(
                {"error": "client_id, tenant_id and redirect_uri must be configured before connecting."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        auth_url = (
            f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize?"
            + urlencode({
                "client_id": client_id,
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": "https://outlook.office365.com/SMTP.Send offline_access",
                "response_mode": "query",
            })
        )
        return Response({"auth_url": auth_url})


class SmtpOAuth2MicrosoftCallbackView(APIView):
    """
    Public callback endpoint registered as the redirect_uri in Azure AD.
    Microsoft redirects here with ?code=... after user consent.
    Exchanges the code for tokens, stores them, then redirects to the admin portal.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        import msal

        admin_frontend_url = getattr(settings, "ADMIN_FRONTEND_URL", "").rstrip("/")
        return_path = f"{admin_frontend_url}/admin/global-config"

        code = request.query_params.get("code")
        error = request.query_params.get("error")
        error_description = request.query_params.get("error_description", "")

        if error or not code:
            logger.warning("Microsoft OAuth2 callback error: %s — %s", error, error_description)
            return HttpResponseRedirect(
                f"{return_path}?oauth2_status=error&message={error_description or error or 'Authorization denied'}"
            )

        cfg = EmailConfigService.get_smtp_oauth2_microsoft_config()
        client_id = cfg.get("client_id")
        tenant_id = cfg.get("tenant_id")
        redirect_uri = cfg.get("redirect_uri")

        if not all([client_id, tenant_id, redirect_uri]):
            return HttpResponseRedirect(f"{return_path}?oauth2_status=error&message=Provider+not+configured")

        try:
            app = msal.ConfidentialClientApplication(
                client_id=client_id,
                client_credential=cfg.get("client_secret"),
                authority=f"https://login.microsoftonline.com/{tenant_id}",
            )
            result = app.acquire_token_by_authorization_code(
                code=code,
                scopes=["https://outlook.office365.com/SMTP.Send"],
                redirect_uri=redirect_uri,
            )
        except Exception:
            logger.exception("Microsoft OAuth2 token exchange failed")
            return HttpResponseRedirect(f"{return_path}?oauth2_status=error&message=Token+exchange+failed")

        if "access_token" not in result:
            err_msg = result.get("error_description") or result.get("error") or "Unknown error"
            logger.error("Microsoft OAuth2 token exchange error: %s", err_msg)
            return HttpResponseRedirect(
                f"{return_path}?oauth2_status=error&message={err_msg.replace(' ', '+')}"
            )

        EmailConfigService.set_bulk({
            "smtp_oauth2_microsoft.access_token": result["access_token"],
            "smtp_oauth2_microsoft.refresh_token": result.get("refresh_token", ""),
        })
        logger.info("Microsoft SMTP OAuth2 tokens stored successfully")
        return HttpResponseRedirect(f"{return_path}?oauth2_status=success&provider=smtp_oauth2_microsoft")


# ---------------------------------------------------------------------------
# Microsoft Graph API
# ---------------------------------------------------------------------------

class MicrosoftGraphConfigView(APIView):
    """GET current config (client_secret masked) / PUT to update."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EmailConfigService.get_microsoft_graph_config_masked())

    def put(self, request):
        data = request.data
        unknown = set(data.keys()) - set(MICROSOFT_GRAPH_KEYS)
        if unknown:
            return Response(
                {"error": f"Unknown fields: {sorted(unknown)}. Allowed: {MICROSOFT_GRAPH_KEYS}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not data:
            return Response({"error": "No fields provided."}, status=status.HTTP_400_BAD_REQUEST)
        EmailConfigService.set_microsoft_graph_config(data, admin_user=request.user)
        return Response(EmailConfigService.get_microsoft_graph_config_masked())
