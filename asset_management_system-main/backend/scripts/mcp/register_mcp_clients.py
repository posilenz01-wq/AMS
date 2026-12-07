#!/usr/bin/env python
"""
Manual registration of MCP clients in Auth0 (cloud). Dry-run by default.

  python scripts/mcp/register_mcp_clients.py create-api      [--apply]
  python scripts/mcp/register_mcp_clients.py create-client --provider claude   [--apply]
  python scripts/mcp/register_mcp_clients.py create-client --provider chatgpt  --callback-url <url shown by ChatGPT> [--apply]
  python scripts/mcp/register_mcp_clients.py create-client --provider copilot  --callback-url <url shown by Copilot Studio> [--apply]

Env: AUTH0_DOMAIN, AUTH0_MANAGEMENT_CLIENT_ID, AUTH0_MANAGEMENT_CLIENT_SECRET, MCP_RESOURCE_URL
(same variables as the backend; use the Management API M2M app already configured).

STATUS: payloads follow Auth0 Management API v2 but this script is UNTESTED against a live
tenant - run dry-run, review, apply in a non-prod tenant first.

NOT done here (do once in the Auth0 dashboard, see apps/mcp_server/README.md):
  * Tenant setting: enable the "Resource Parameter Compatibility Profile" (clients send
    RFC 8707 `resource`, Auth0 natively wants `audience`).
  * Third-party client access to the API (user access policy / consent) - verify behaviour.
The client secret is printed ONCE on apply. Store it in Key Vault / the GitLab->KV secret
sync flow, never in git.
"""

import argparse
import json
import os
import sys

import requests

# VERIFY against each vendor's current docs before applying - these change.
PROVIDERS = {
    "claude": {
        "name": "AMS MCP - Claude",
        "callbacks": [
            "https://claude.ai/api/mcp/auth_callback",
            "https://claude.com/api/mcp/auth_callback",  # announced future domain
        ],
        "needs_callback_arg": False,
    },
    "chatgpt": {
        "name": "AMS MCP - ChatGPT",
        # Newer ChatGPT connectors show a per-connector URI (chatgpt.com/connector/oauth/<id>);
        # legacy fixed URI kept for already-published apps.
        "callbacks": ["https://chatgpt.com/connector_platform_oauth_redirect"],
        "needs_callback_arg": True,
    },
    "copilot": {
        "name": "AMS MCP - Microsoft Copilot",
        # Copilot Studio generates the redirect URL only AFTER the connection is created.
        "callbacks": [],
        "needs_callback_arg": True,
    },
}

# No OAuth scopes: access is decided by the user's internal AMS permissions (REST views).
SCOPES: list[dict] = []


def mgmt_token(domain: str) -> str:
    r = requests.post(
        f"https://{domain}/oauth/token",
        json={
            "grant_type": "client_credentials",
            "client_id": os.environ["AUTH0_MANAGEMENT_CLIENT_ID"],
            "client_secret": os.environ["AUTH0_MANAGEMENT_CLIENT_SECRET"],
            "audience": f"https://{domain}/api/v2/",
        },
        timeout=15,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def api_payload(resource_url: str) -> dict:
    return {
        "identifier": resource_url,  # immutable after creation
        "name": "AMS MCP API",
        "signing_alg": "RS256",
        "scopes": SCOPES,
        "allow_offline_access": True,  # refresh tokens
        "token_lifetime": 3600,
    }


def client_payload(provider: str, extra_callbacks: list[str]) -> dict:
    p = PROVIDERS[provider]
    return {
        "name": p["name"],
        "app_type": "regular_web",
        "callbacks": p["callbacks"] + extra_callbacks,
        "grant_types": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_method": "client_secret_post",
        "oidc_conformant": True,
        "is_first_party": False,
        "organization_usage": "require",  # our tenant resolution needs org_id in the token
        "organization_require_behavior": "pre_login_prompt",
        "refresh_token": {"rotation_type": "rotating", "expiration_type": "expiring"},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["create-api", "create-client"])
    ap.add_argument("--provider", choices=sorted(PROVIDERS))
    ap.add_argument("--callback-url", action="append", default=[])
    ap.add_argument("--apply", action="store_true", help="actually call Auth0 (default: print only)")
    a = ap.parse_args()

    domain = os.environ.get("AUTH0_DOMAIN", "")
    resource_url = os.environ.get("MCP_RESOURCE_URL", "")
    if not domain or not resource_url:
        sys.exit("AUTH0_DOMAIN and MCP_RESOURCE_URL must be set")

    if a.command == "create-api":
        path, payload = "resource-servers", api_payload(resource_url)
    else:
        if not a.provider:
            sys.exit("--provider is required")
        if PROVIDERS[a.provider]["needs_callback_arg"] and not a.callback_url:
            sys.exit(f"--callback-url is required for {a.provider} (copy it from the vendor's connector UI)")
        path, payload = "clients", client_payload(a.provider, a.callback_url)

    print(f"POST https://{domain}/api/v2/{path}\n{json.dumps(payload, indent=2)}")
    if not a.apply:
        print("\n[dry-run] nothing sent. Re-run with --apply.")
        return 0

    r = requests.post(
        f"https://{domain}/api/v2/{path}",
        headers={"Authorization": f"Bearer {mgmt_token(domain)}"},
        json=payload,
        timeout=15,
    )
    if not r.ok:
        sys.exit(f"Auth0 error {r.status_code}: {r.text}")
    body = r.json()
    if a.command == "create-client":
        print(f"\nclient_id:     {body['client_id']}")
        print(f"client_secret: {body['client_secret']}   <-- shown once, store in Key Vault")
    else:
        print(f"\nCreated API id={body.get('id')} identifier={body.get('identifier')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
