import logging

from apps.core.email_backends.oauth2_smtp_base import OAuth2SMTPEmailBackend

logger = logging.getLogger(__name__)


class MicrosoftSMTPOAuth2Backend(OAuth2SMTPEmailBackend):
    """
    SMTP sender for Microsoft 365 / Exchange Online using OAuth2 XOAUTH2.

    Uses the Authorization Code flow: an admin performs a one-time consent to grant
    the app delegated Mail.Send permission. The resulting refresh token is stored in
    GlobalConfig and exchanged for access tokens at send time via MSAL.

    Required config keys: client_id, client_secret, tenant_id, from_email
    Optional: from_name
    Runtime-populated (after OAuth dance): refresh_token, access_token
    """

    SMTP_HOST = "smtp.office365.com"
    SMTP_PORT = 587
    TOKEN_SCOPES = ["https://outlook.office365.com/.default"]

    @classmethod
    def required_keys(cls) -> list[str]:
        return ["client_id", "client_secret", "tenant_id", "from_email"]

    def _get_access_token(self) -> str:
        import msal

        refresh_token = self.config.get("refresh_token")
        if not refresh_token:
            raise RuntimeError(
                "Microsoft SMTP OAuth2 is not connected. "
                "Complete the OAuth2 authorization flow in the admin portal first."
            )

        app = msal.ConfidentialClientApplication(
            client_id=self.config["client_id"],
            client_credential=self.config["client_secret"],
            authority=f"https://login.microsoftonline.com/{self.config['tenant_id']}",
        )
        result = app.acquire_token_by_refresh_token(
            refresh_token=refresh_token,
            scopes=self.TOKEN_SCOPES,
        )

        if "access_token" not in result:
            error = result.get("error_description") or result.get("error") or "Unknown error"
            raise RuntimeError(f"Microsoft SMTP OAuth2 token refresh failed: {error}")

        # Persist updated tokens (refresh token may rotate)
        from apps.multi_tenancy.services.email_config_service import EmailConfigService

        updates = {"smtp_oauth2_microsoft.access_token": result["access_token"]}
        if "refresh_token" in result:
            updates["smtp_oauth2_microsoft.refresh_token"] = result["refresh_token"]
        EmailConfigService.set_bulk(updates)

        return result["access_token"]
