import logging

import requests

from apps.core.email_backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

GRAPH_SEND_URL = "https://graph.microsoft.com/v1.0/users/{from_email}/sendMail"


class MicrosoftGraphEmailBackend(BaseEmailBackend):
    """
    Email sender using Microsoft Graph API with the Client Credentials OAuth2 flow.

    The app must have the Mail.Send application permission granted in Azure AD
    (no user login required). Credentials are entered by the admin in the portal.

    Required config keys: client_id, client_secret, tenant_id, from_email
    Optional: from_name
    """

    TOKEN_SCOPES = ["https://graph.microsoft.com/.default"]

    @classmethod
    def required_keys(cls) -> list[str]:
        return ["client_id", "client_secret", "tenant_id", "from_email"]

    def _get_access_token(self) -> str:
        from azure.identity import ClientSecretCredential

        credential = ClientSecretCredential(
            tenant_id=self.config["tenant_id"],
            client_id=self.config["client_id"],
            client_secret=self.config["client_secret"],
        )
        token = credential.get_token("https://graph.microsoft.com/.default")
        return token.token

    def _build_payload(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> dict:
        recipients = [to] if isinstance(to, str) else to
        to_recipients = [{"emailAddress": {"address": addr}} for addr in recipients]

        from_name = self.config.get("from_name", "")
        from_email = self.config["from_email"]
        sender = {"emailAddress": {"name": from_name, "address": from_email}} if from_name else {"emailAddress": {"address": from_email}}

        body_content = html_body or text_body
        body_type = "HTML" if html_body else "Text"

        message: dict = {
            "subject": subject,
            "body": {"contentType": body_type, "content": body_content},
            "toRecipients": to_recipients,
            "from": sender,
        }
        if reply_to:
            message["replyTo"] = [{"emailAddress": {"address": reply_to}}]

        return {"message": message, "saveToSentItems": False}

    def send(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> bool:
        try:
            token = self._get_access_token()
            url = GRAPH_SEND_URL.format(from_email=self.config["from_email"])
            payload = self._build_payload(to, subject, html_body, text_body, reply_to)
            response = requests.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                timeout=15,
            )
            if response.status_code == 202:
                return True
            logger.error(
                "Microsoft Graph send failed: %s %s",
                response.status_code,
                response.text,
            )
            return False
        except Exception:
            logger.exception("Microsoft Graph send raised an exception")
            return False

    def send_bulk(self, messages: list[dict]) -> list[bool]:
        return [
            self.send(
                to=m["to"],
                subject=m["subject"],
                html_body=m.get("html_body", ""),
                text_body=m.get("text_body", ""),
                reply_to=m.get("reply_to"),
            )
            for m in messages
        ]
