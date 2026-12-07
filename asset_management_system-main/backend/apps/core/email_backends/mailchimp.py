import logging

import requests

from apps.core.email_backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

MANDRILL_SEND_URL = "https://mandrillapp.com/api/1.0/messages/send"


class MailchimpEmailBackend(BaseEmailBackend):

    @classmethod
    def required_keys(cls) -> list[str]:
        return ["api_key", "from_email"]

    def _build_payload(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> dict:
        recipients = [to] if isinstance(to, str) else to
        to_list = [{"email": addr, "type": "to"} for addr in recipients]
        from_name = self.config.get("from_name", "")
        message: dict = {
            "html": html_body,
            "subject": subject,
            "from_email": self.config["from_email"],
            "to": to_list,
        }
        if from_name:
            message["from_name"] = from_name
        if text_body:
            message["text"] = text_body
        if reply_to:
            message["headers"] = {"Reply-To": reply_to}
        return {"key": self.config["api_key"], "message": message}

    def _post(self, payload: dict) -> list[dict]:
        resp = requests.post(MANDRILL_SEND_URL, json=payload, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def send(
        self,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        reply_to: str | None = None,
    ) -> bool:
        try:
            results = self._post(self._build_payload(to, subject, html_body, text_body, reply_to))
            rejected = [r for r in results if r.get("status") in ("rejected", "invalid")]
            if rejected:
                logger.warning("Mailchimp rejected %d recipient(s): %s", len(rejected), rejected)
            return all(r.get("status") not in ("rejected", "invalid") for r in results)
        except Exception:
            logger.exception("Mailchimp send failed")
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
