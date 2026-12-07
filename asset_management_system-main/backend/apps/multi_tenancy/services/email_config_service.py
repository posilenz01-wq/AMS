from apps.multi_tenancy.models import GlobalConfig

VALID_PROVIDERS = ("SMTP", "MAILCHIMP", "SENDGRID", "SMTP_OAUTH2_MICROSOFT", "MICROSOFT_GRAPH")

SMTP_KEYS = ("host", "port", "username", "password", "use_tls", "from_email", "from_name")
MAILCHIMP_KEYS = ("api_key", "from_email", "from_name")
SENDGRID_KEYS = ("api_key", "from_email", "from_name")
SMTP_OAUTH2_MICROSOFT_KEYS = ("client_id", "client_secret", "tenant_id", "from_email", "from_name", "redirect_uri")
MICROSOFT_GRAPH_KEYS = ("client_id", "client_secret", "tenant_id", "from_email", "from_name")

SENSITIVE_KEYS = {"password", "api_key"}


class EmailConfigService:
    PREFIX = "email."

    @classmethod
    def _full_key(cls, key: str) -> str:
        return f"{cls.PREFIX}{key}"

    @classmethod
    def get(cls, key: str):
        """Return the raw JSON value (str, int, bool, dict, list) or None."""
        return (
            GlobalConfig.objects.using("default")
            .filter(key=cls._full_key(key))
            .values_list("value", flat=True)
            .first()
        )

    @classmethod
    def set(cls, key: str, value, admin_user=None):
        from apps.core.email_backends.manager import MailManager

        obj, _ = GlobalConfig.objects.using("default").update_or_create(
            key=cls._full_key(key),
            defaults={"value": value},
        )
        MailManager.invalidate_cache()
        return obj

    @classmethod
    def set_bulk(cls, mapping: dict, admin_user=None):
        from apps.core.email_backends.manager import MailManager

        for key, value in mapping.items():
            GlobalConfig.objects.using("default").update_or_create(
                key=cls._full_key(key),
                defaults={"value": value},
            )
        MailManager.invalidate_cache()

    # ------------------------------------------------------------------
    # Active provider
    # ------------------------------------------------------------------

    @classmethod
    def get_active_provider(cls) -> str | None:
        return cls.get("active_provider")

    @classmethod
    def set_active_provider(cls, provider: str, admin_user=None):
        provider = provider.upper()
        if provider not in VALID_PROVIDERS:
            raise ValueError(f"Invalid provider '{provider}'. Choose from {VALID_PROVIDERS}.")
        cls.set("active_provider", provider, admin_user)

    # ------------------------------------------------------------------
    # SMTP (legacy)
    # ------------------------------------------------------------------

    @classmethod
    def get_smtp_config(cls) -> dict:
        return {
            "host": cls.get("smtp.host") or "",
            "port": cls.get("smtp.port") or 587,
            "username": cls.get("smtp.username") or "",
            "password": cls.get("smtp.password") or "",
            "use_tls": cls.get("smtp.use_tls") if cls.get("smtp.use_tls") is not None else True,
            "from_email": cls.get("smtp.from_email") or "",
            "from_name": cls.get("smtp.from_name") or "",
        }

    @classmethod
    def set_smtp_config(cls, config: dict, admin_user=None):
        cls.set_bulk({f"smtp.{k}": v for k, v in config.items()}, admin_user)

    @classmethod
    def get_smtp_config_masked(cls) -> dict:
        cfg = cls.get_smtp_config()
        if cfg["password"]:
            cfg["password"] = "***"
        return cfg

    # ------------------------------------------------------------------
    # Mailchimp
    # ------------------------------------------------------------------

    @classmethod
    def get_mailchimp_config(cls) -> dict:
        return {
            "api_key": cls.get("mailchimp.api_key") or "",
            "from_email": cls.get("mailchimp.from_email") or "",
            "from_name": cls.get("mailchimp.from_name") or "",
        }

    @classmethod
    def set_mailchimp_config(cls, config: dict, admin_user=None):
        cls.set_bulk({f"mailchimp.{k}": v for k, v in config.items()}, admin_user)

    @classmethod
    def get_mailchimp_config_masked(cls) -> dict:
        cfg = cls.get_mailchimp_config()
        if cfg["api_key"]:
            cfg["api_key"] = "***"
        return cfg

    # ------------------------------------------------------------------
    # SendGrid
    # ------------------------------------------------------------------

    @classmethod
    def get_sendgrid_config(cls) -> dict:
        return {
            "api_key": cls.get("sendgrid.api_key") or "",
            "from_email": cls.get("sendgrid.from_email") or "",
            "from_name": cls.get("sendgrid.from_name") or "",
        }

    @classmethod
    def set_sendgrid_config(cls, config: dict, admin_user=None):
        cls.set_bulk({f"sendgrid.{k}": v for k, v in config.items()}, admin_user)

    @classmethod
    def get_sendgrid_config_masked(cls) -> dict:
        cfg = cls.get_sendgrid_config()
        if cfg["api_key"]:
            cfg["api_key"] = "***"
        return cfg

    # ------------------------------------------------------------------
    # SMTP OAuth2 Microsoft
    # ------------------------------------------------------------------

    @classmethod
    def get_smtp_oauth2_microsoft_config(cls) -> dict:
        """Full config including tokens — for internal backend use only."""
        return {
            "client_id": cls.get("smtp_oauth2_microsoft.client_id") or "",
            "client_secret": cls.get("smtp_oauth2_microsoft.client_secret") or "",
            "tenant_id": cls.get("smtp_oauth2_microsoft.tenant_id") or "",
            "from_email": cls.get("smtp_oauth2_microsoft.from_email") or "",
            "from_name": cls.get("smtp_oauth2_microsoft.from_name") or "",
            "redirect_uri": cls.get("smtp_oauth2_microsoft.redirect_uri") or "",
            "access_token": cls.get("smtp_oauth2_microsoft.access_token") or "",
            "refresh_token": cls.get("smtp_oauth2_microsoft.refresh_token") or "",
        }

    @classmethod
    def set_smtp_oauth2_microsoft_config(cls, config: dict, admin_user=None):
        cls.set_bulk({f"smtp_oauth2_microsoft.{k}": v for k, v in config.items()}, admin_user)

    @classmethod
    def get_smtp_oauth2_microsoft_config_masked(cls) -> dict:
        cfg = cls.get_smtp_oauth2_microsoft_config()
        for sensitive_key in ("client_secret", "access_token", "refresh_token"):
            if cfg[sensitive_key]:
                cfg[sensitive_key] = "***"
        return cfg

    @classmethod
    def get_smtp_oauth2_microsoft_status(cls) -> dict:
        refresh_token = cls.get("smtp_oauth2_microsoft.refresh_token")
        return {"connected": bool(refresh_token)}

    # ------------------------------------------------------------------
    # Microsoft Graph API
    # ------------------------------------------------------------------

    @classmethod
    def get_microsoft_graph_config(cls) -> dict:
        return {
            "client_id": cls.get("microsoft_graph.client_id") or "",
            "client_secret": cls.get("microsoft_graph.client_secret") or "",
            "tenant_id": cls.get("microsoft_graph.tenant_id") or "",
            "from_email": cls.get("microsoft_graph.from_email") or "",
            "from_name": cls.get("microsoft_graph.from_name") or "",
        }

    @classmethod
    def set_microsoft_graph_config(cls, config: dict, admin_user=None):
        cls.set_bulk({f"microsoft_graph.{k}": v for k, v in config.items()}, admin_user)

    @classmethod
    def get_microsoft_graph_config_masked(cls) -> dict:
        cfg = cls.get_microsoft_graph_config()
        if cfg["client_secret"]:
            cfg["client_secret"] = "***"
        return cfg
