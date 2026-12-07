import logging
import time

from apps.core.email_backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class MailManager:
    _cached_backend: BaseEmailBackend | None = None
    _cache_loaded_at: float = 0.0
    _TTL: float = 300.0  # seconds; workers pick up config changes within this window

    @classmethod
    def invalidate_cache(cls) -> None:
        cls._cached_backend = None
        cls._cache_loaded_at = 0.0

    @classmethod
    def get_backend(cls) -> BaseEmailBackend:
        if cls._cached_backend is None or (time.monotonic() - cls._cache_loaded_at) > cls._TTL:
            cls._cached_backend = cls._build_backend()
            cls._cache_loaded_at = time.monotonic()
        return cls._cached_backend

    @classmethod
    def _build_backend(cls) -> BaseEmailBackend:
        from apps.multi_tenancy.services.email_config_service import EmailConfigService
        from apps.core.email_backends.smtp import SMTPEmailBackend
        from apps.core.email_backends.mailchimp import MailchimpEmailBackend
        from apps.core.email_backends.sendgrid import SendGridEmailBackend
        from apps.core.email_backends.microsoft_smtp_oauth2 import MicrosoftSMTPOAuth2Backend
        from apps.core.email_backends.microsoft_graph import MicrosoftGraphEmailBackend

        provider = EmailConfigService.get_active_provider()
        if not provider:
            raise RuntimeError(
                "No active email provider configured. "
                "Set 'email.active_provider' in GlobalConfig via the admin portal."
            )

        registry = {
            "SMTP": (SMTPEmailBackend, EmailConfigService.get_smtp_config),
            "MAILCHIMP": (MailchimpEmailBackend, EmailConfigService.get_mailchimp_config),
            "SENDGRID": (SendGridEmailBackend, EmailConfigService.get_sendgrid_config),
            "SMTP_OAUTH2_MICROSOFT": (MicrosoftSMTPOAuth2Backend, EmailConfigService.get_smtp_oauth2_microsoft_config),
            "MICROSOFT_GRAPH": (MicrosoftGraphEmailBackend, EmailConfigService.get_microsoft_graph_config),
        }

        if provider not in registry:
            raise RuntimeError(f"Unknown email provider '{provider}'.")

        backend_cls, config_fn = registry[provider]
        return backend_cls(config_fn())

    @classmethod
    def _footer_html(cls) -> str:
        from django.conf import settings
        base = getattr(settings, "FRONTEND_BASE_URL", "").rstrip("/")
        preferences_url = f"{base}/notification-preferences"
        privacy_url = f"{base}/privacy-policy/"
        return (
            '<div style="margin-top:32px;padding-top:16px;border-top:1px solid #e0e0e0;'
            'text-align:center;font-size:12px;color:#9e9e9e;font-family:Arial,sans-serif;">'
            "<p style=\"margin:0 0 8px;\">You're receiving this email because you have an account "
            "with Asset Management System.</p>"
            '<p style="margin:0;">'
            f'<a href="{preferences_url}" style="color:#9e9e9e;text-decoration:underline;">Manage Preferences</a>'
            '<span style="margin:0 8px;">&middot;</span>'
            f'<a href="{privacy_url}" style="color:#9e9e9e;text-decoration:underline;">Privacy Policy</a>'
            "</p>"
            "</div>"
        )

    @classmethod
    def _footer_text(cls) -> str:
        from django.conf import settings
        base = getattr(settings, "FRONTEND_BASE_URL", "").rstrip("/")
        return (
            "\n\n---\n"
            "You're receiving this email because you have an account with Asset Management System.\n"
            f"Manage Preferences: {base}/notification-preferences\n"
            f"Privacy Policy: {base}/privacy-policy/"
        )

    @classmethod
    def send(
        cls,
        to: str | list,
        subject: str,
        html_body: str,
        text_body: str = "",
        **kwargs,
    ) -> bool:
        # Wrap body so footer is always the last element regardless of template structure
        html_with_footer = f"<div>{html_body}</div>" + cls._footer_html()
        text_with_footer = (text_body + cls._footer_text()) if text_body else text_body
        return cls.get_backend().send(to, subject, html_with_footer, text_with_footer, **kwargs)

    @classmethod
    def send_bulk(cls, messages: list[dict]) -> list[bool]:
        return cls.get_backend().send_bulk(messages)
