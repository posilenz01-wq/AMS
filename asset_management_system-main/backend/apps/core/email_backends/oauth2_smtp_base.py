import base64
import logging
import smtplib
from abc import ABC, abstractmethod
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from apps.core.email_backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class OAuth2SMTPEmailBackend(BaseEmailBackend, ABC):
    """
    ABC for SMTP backends that authenticate with OAuth2 (XOAUTH2 SASL mechanism).

    Subclasses must:
    - Set SMTP_HOST and SMTP_PORT class attributes
    - Implement _get_access_token() to return a valid Bearer token

    Extend this to support additional OAuth2 providers (e.g. Google Workspace SMTP).
    """

    SMTP_HOST: str
    SMTP_PORT: int

    @abstractmethod
    def _get_access_token(self) -> str:
        """Return a valid OAuth2 access token for the configured mailbox user."""
        ...

    def _from_address(self) -> str:
        name = self.config.get("from_name", "")
        email = self.config["from_email"]
        return f"{name} <{email}>" if name else email

    def _build_message(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> MIMEMultipart:
        recipients = [to] if isinstance(to, str) else to
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = self._from_address()
        msg["To"] = ", ".join(recipients)
        if reply_to:
            msg["Reply-To"] = reply_to
        if text_body:
            msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))
        return msg

    def _build_xoauth2_string(self, access_token: str) -> str:
        from_email = self.config["from_email"]
        raw = f"user={from_email}\x01auth=Bearer {access_token}\x01\x01"
        return base64.b64encode(raw.encode("ascii")).decode("ascii")

    def _connect(self) -> smtplib.SMTP:
        token = self._get_access_token()
        auth_string = self._build_xoauth2_string(token)
        smtp = smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT, timeout=15)
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.docmd("AUTH", f"XOAUTH2 {auth_string}")
        return smtp

    def send(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> bool:
        recipients = [to] if isinstance(to, str) else to
        try:
            msg = self._build_message(to, subject, html_body, text_body, reply_to)
            with self._connect() as smtp:
                smtp.sendmail(self.config["from_email"], recipients, msg.as_string())
            return True
        except Exception:
            logger.exception("OAuth2 SMTP send failed to %s", recipients)
            return False

    def send_bulk(self, messages: list[dict]) -> list[bool]:
        results = []
        try:
            with self._connect() as smtp:
                for msg_data in messages:
                    try:
                        to = msg_data["to"]
                        recipients = [to] if isinstance(to, str) else to
                        msg = self._build_message(
                            to=to,
                            subject=msg_data["subject"],
                            html_body=msg_data.get("html_body", ""),
                            text_body=msg_data.get("text_body", ""),
                            reply_to=msg_data.get("reply_to"),
                        )
                        smtp.sendmail(self.config["from_email"], recipients, msg.as_string())
                        results.append(True)
                    except Exception:
                        logger.exception("OAuth2 SMTP bulk send failed for one message")
                        results.append(False)
        except Exception:
            logger.exception("OAuth2 SMTP bulk connection failed")
            results = [False] * len(messages)
        return results
