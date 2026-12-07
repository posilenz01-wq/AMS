"""
Environment-variable check service.

Reports, for the current deployment mode (INFRA_PROVIDER), which predefined
config values are expected and whether each is populated. Reads exclusively from
Django settings (settings.base maps each env var → a same-named setting); app
code never touches os.environ. Returns ONLY booleans and a coarse tri-state
("not_defined" | "set_empty" | "set") — secret values are never included in the
response.

Backs the admin portal's Global Configuration → Environment section.
"""

from django.conf import settings

from apps.core.infrastructure.utils import get_infra_provider, is_onprem


# Each entry: (env_var_name, required)
# Groups keep the admin UI readable. "required" drives the overall all_ok flag.
_COMMON_GROUP = (
    "Core",
    [
        ("INFRA_PROVIDER", True),
        ("ENVIRONMENT", False),
        ("SECRET_KEY", True),
    ],
)

_CLOUD_GROUPS = [
    _COMMON_GROUP,
    (
        "Secrets — Azure Key Vault",
        [
            ("AZURE_KEY_VAULT_URL", True),
            ("AZURE_SUBSCRIPTION_ID", False),
            ("AZURE_TENANT_ID", False),
            ("AZURE_CLIENT_ID", False),
            ("AZURE_CLIENT_SECRET", False),
        ],
    ),
    (
        "Identity — Auth0",
        [
            ("AUTH0_DOMAIN", True),
            ("AUTH0_API_IDENTIFIER", True),
            ("AUTH0_CLIENT_ID", True),
            ("AUTH0_CLIENT_SECRET", True),
            ("AUTH0_MANAGEMENT_CLIENT_ID", True),
            ("AUTH0_MANAGEMENT_CLIENT_SECRET", True),
        ],
    ),
]

_ONPREM_GROUPS = [
    _COMMON_GROUP,
    (
        "Secrets — HashiCorp Vault",
        [
            ("HASHICORP_VAULT_URL", True),
            # Auth mode is "token OR (role_id + secret_id)" — see the synthetic
            # entry added in _onprem_vault_auth_ok(); the individual vars are
            # therefore reported as optional.
            ("HASHICORP_VAULT_TOKEN", False),
            ("HASHICORP_VAULT_ROLE_ID", False),
            ("HASHICORP_VAULT_SECRET_ID", False),
        ],
    ),
    (
        "Identity — Authentik (OIDC)",
        [
            ("OIDC_RP_CLIENT_ID", True),
            ("OIDC_RP_CLIENT_SECRET", True),
            ("OIDC_OP_JWKS_ENDPOINT", True),
            ("OIDC_OP_ISSUER", False),
            ("OIDC_RP_CLIENT_ID_ADMIN", True),
            ("OIDC_OP_ISSUER_ADMIN", False),
            ("AUTHENTIK_URL", True),
            ("AUTHENTIK_API_TOKEN", True),
        ],
    ),
    (
        "Storage — MinIO",
        [
            ("AWS_S3_ENDPOINT_URL", True),
            ("AWS_ACCESS_KEY_ID", True),
            ("AWS_SECRET_ACCESS_KEY", True),
            ("AWS_STORAGE_BUCKET_NAME", True),
        ],
    ),
]


class EnvironmentCheckService:
    """Check predefined environment variables based on the active infra."""

    # Sentinel distinct from any real setting value, so a missing attribute is
    # distinguishable from one that is present but None/empty.
    _MISSING = object()

    @classmethod
    def _state(cls, name: str) -> str:
        # Read from Django settings only (settings.base maps each env var → a
        # same-named setting). Report a tri-state:
        #   "not_defined" — attribute missing or None
        #   "set_empty"   — defined but empty / whitespace-only
        #   "set"         — defined with a non-empty value
        raw = getattr(settings, name, cls._MISSING)
        if raw is cls._MISSING or raw is None:
            return "not_defined"
        if not str(raw).strip():
            return "set_empty"
        return "set"

    @classmethod
    def _is_set(cls, name: str) -> bool:
        # "Set" means a real, non-empty value. Empty ("set_empty") does NOT
        # satisfy a required var — an empty required secret is broken.
        return cls._state(name) == "set"

    @staticmethod
    def _onprem_vault_auth_ok() -> bool:
        token = EnvironmentCheckService._is_set("HASHICORP_VAULT_TOKEN")
        approle = (
            EnvironmentCheckService._is_set("HASHICORP_VAULT_ROLE_ID")
            and EnvironmentCheckService._is_set("HASHICORP_VAULT_SECRET_ID")
        )
        return token or approle

    @classmethod
    def check(cls) -> dict:
        onprem = is_onprem()
        group_defs = _ONPREM_GROUPS if onprem else _CLOUD_GROUPS

        groups = []
        all_ok = True

        for group_name, variables in group_defs:
            var_rows = []
            for var_name, required in variables:
                state = cls._state(var_name)
                is_set = state == "set"
                if required and not is_set:
                    all_ok = False
                var_rows.append({
                    "name": var_name,
                    "required": required,
                    "is_set": is_set,
                    "state": state,
                })

            # Synthetic derived check for the Vault "token OR AppRole" rule.
            if onprem and group_name.startswith("Secrets"):
                auth_ok = cls._onprem_vault_auth_ok()
                if not auth_ok:
                    all_ok = False
                var_rows.append({
                    "name": "Vault auth (HASHICORP_VAULT_TOKEN or ROLE_ID+SECRET_ID)",
                    "required": True,
                    "is_set": auth_ok,
                    # Compound check — no "empty" notion; map the boolean.
                    "state": "set" if auth_ok else "not_defined",
                    "derived": True,
                })

            groups.append({"name": group_name, "variables": var_rows})

        return {
            "infra_provider": get_infra_provider(),
            "is_onprem": onprem,
            "all_ok": all_ok,
            "groups": groups,
        }
