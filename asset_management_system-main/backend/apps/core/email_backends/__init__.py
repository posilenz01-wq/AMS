from apps.core.email_backends.base import BaseEmailBackend
from apps.core.email_backends.manager import MailManager
from apps.core.email_backends.oauth2_smtp_base import OAuth2SMTPEmailBackend
from apps.core.email_backends.microsoft_smtp_oauth2 import MicrosoftSMTPOAuth2Backend
from apps.core.email_backends.microsoft_graph import MicrosoftGraphEmailBackend

__all__ = [
    "BaseEmailBackend",
    "MailManager",
    "OAuth2SMTPEmailBackend",
    "MicrosoftSMTPOAuth2Backend",
    "MicrosoftGraphEmailBackend",
]
