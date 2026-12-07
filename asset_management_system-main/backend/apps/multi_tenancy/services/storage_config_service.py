from apps.multi_tenancy.models import GlobalConfig

CORS_ORIGINS_KEY = "storage.cors.allowed_origins"


class StorageConfigService:
    PREFIX = "storage."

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
        obj, _ = GlobalConfig.objects.using("default").update_or_create(
            key=cls._full_key(key),
            defaults={"value": value},
        )
        return obj

    # ------------------------------------------------------------------
    # CORS allowed origins
    # ------------------------------------------------------------------

    @classmethod
    def get_cors_origins(cls) -> list:
        origins = cls.get("cors.allowed_origins")
        return origins if isinstance(origins, list) else []

    @classmethod
    def set_cors_origins(cls, origins: list, admin_user=None):
        if not isinstance(origins, list):
            raise ValueError("allowed_origins must be a list of strings.")

        cleaned = []
        for origin in origins:
            if not isinstance(origin, str):
                raise ValueError("Each allowed origin must be a string.")
            trimmed = origin.strip()
            if not trimmed:
                raise ValueError("Allowed origins cannot be empty strings.")
            if trimmed not in cleaned:
                cleaned.append(trimmed)

        cls.set("cors.allowed_origins", cleaned, admin_user)
        return cleaned
