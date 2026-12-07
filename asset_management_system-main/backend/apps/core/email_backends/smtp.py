import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from apps.core.email_backends.base import BaseEmailBackend
from apps.core.infrastructure.utils import is_onprem

logger = logging.getLogger(__name__)


def has_value(value) -> bool:
    """True when a config value is set; a whitespace-only string counts as not set."""
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


class SMTPEmailBackend(BaseEmailBackend):
    """
    Basic SMTP sender.

    Cloud: username and password are mandatory.
    On-prem: username and password are optional so customers can relay through
    an unauthenticated SMTP server. If either is given, both are required.
    """

    @classmethod
    def credentials_optional(cls) -> bool:
        return is_onprem()

    @classmethod
    def required_keys(cls) -> list[str]:
        if cls.credentials_optional():
            return ["host", "port", "from_email"]
        return ["host", "port", "username", "password", "from_email"]

    @classmethod
    def config_error(cls, config: dict) -> str | None:
        """
        Why ``config`` cannot be used to send mail, or None when it can.
        Whitespace-only values count as missing. Shared by the backend itself
        and the admin save API, so a config that cannot send is never saved.
        """
        missing = [k for k in cls.required_keys() if not has_value(config.get(k))]
        if missing:
            return f"{cls.__name__} config is missing required keys: {missing}"
        if has_value(config.get("username")) != has_value(config.get("password")):
            return (
                f"{cls.__name__} config must have both username and password, "
                "or neither for an unauthenticated SMTP server."
            )
        return None

    def _validate(self):
        error = self.config_error(self.config)
        if error:
            raise ValueError(error)

    def _uses_auth(self) -> bool:
        return has_value(self.config.get("username")) and has_value(self.config.get("password"))

    def _from_address(self) -> str:
        name = (self.config.get("from_name") or "").strip()
        email = str(self.config["from_email"]).strip()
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

    def _connect(self) -> smtplib.SMTP:
        host = str(self.config["host"]).strip()
        port = int(self.config["port"])
        use_tls = self.config.get("use_tls", True)
        smtp = smtplib.SMTP(host, port, timeout=10)
        if use_tls:
            smtp.starttls()
        if self._uses_auth():
            # Passwords are used exactly as stored (spaces can be part of one).
            smtp.login(str(self.config["username"]).strip(), self.config["password"])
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
            logger.exception("SMTP send failed to %s", recipients)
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
                        logger.exception("SMTP bulk send failed for one message")
                        results.append(False)
        except Exception:
            logger.exception("SMTP bulk connection failed")
            results = [False] * len(messages)
        return results
