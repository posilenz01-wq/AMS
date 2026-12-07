import logging

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To, ReplyTo

from apps.core.email_backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class SendGridEmailBackend(BaseEmailBackend):

    @classmethod
    def required_keys(cls) -> list[str]:
        return ["api_key", "from_email"]

    def _client(self) -> SendGridAPIClient:
        return SendGridAPIClient(self.config["api_key"])

    def _from_address(self) -> str:
        name = self.config.get("from_name", "")
        email = self.config["from_email"]
        return f"{name} <{email}>" if name else email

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
            message = Mail(
                from_email=self._from_address(),
                to_emails=[To(addr) for addr in recipients],
                subject=subject,
                html_content=html_body,
            )
            if text_body:
                message.plain_text_content = text_body
            if reply_to:
                message.reply_to = ReplyTo(reply_to)
            response = self._client().send(message)
            success = 200 <= response.status_code < 300
            if not success:
                logger.warning("SendGrid returned status %s", response.status_code)
            return success
        except Exception:
            logger.exception("SendGrid send failed to %s", recipients)
            return False

    def send_bulk(self, messages: list[dict]) -> list[bool]:
        return [
            self.send(
                to=msg["to"],
                subject=msg["subject"],
                html_body=msg.get("html_body", ""),
                text_body=msg.get("text_body", ""),
                reply_to=msg.get("reply_to"),
            )
            for msg in messages
        ]
