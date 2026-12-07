# HashiCorp Vault Initial Setup — On-Premises AMS

This guide covers first-time initialization of the HashiCorp Vault container used by the on-prem AMS stack: retrieving the root token, creating the `ams` KV v2 engine, writing the ACL policy, setting up AppRole auth for the backend, unsealing after a restart, and wiring the credentials into `.env.onprem`.

For day-2 operations (token rotation, SecretID rotation, backups, incident playbooks) see the companion reference: [`backend/docs/onprem_hashicorp_vault_setup.md`](../onprem_hashicorp_vault_setup.md).

---

## Overview

| Item | Value |
|------|-------|
| Vault image | `hashicorp/vault:1.18` |
| Container name | `vault_ams_instance` |
| Vault UI | `http://<host>:8200/ui` |
| Vault API (host) | `http://<host>:8200` |
| Vault API (internal, used by backend) | `http://vault_ams_instance:8200` |
| Storage backend | `file` (`/vault/data`, volume `vault_data`) |
| Init key-shares / threshold | 5 shares / 3 required to unseal |
| KV v2 mount | `ams` (hardcoded in `settings.HASHICORP_VAULT_MOUNT`, not env-configurable) |
| Secret path prefix | `assetmgmt` (`HASHICORP_VAULT_PATH_PREFIX`, overridable) |
| ACL policy name | `ams-policy` |
| AppRole name | `ams-role` |

---

## Prerequisites

- Docker Compose stack is up: `docker compose -f docker-compose.onprem.yml up -d`
- `vault_ams_instance` is healthy: `docker ps` shows `(healthy)`
- `.env.onprem` exists (copied from `.env.onprem.example`)

---

## Step 1 — Automatic Initialization on First Boot

The `vault-init` one-shot container (service `vault-init`, container `vault_init_ams_instance`) runs automatically after `vault` reports healthy and does the following, idempotently, every time it runs:

1. Checks `vault status` — if not yet initialized, runs `vault operator init -key-shares=5 -key-threshold=3` and writes the result to `/vault/data/vault-init-keys.json` (inside the `vault_data` volume).
2. Checks if Vault is sealed — if so, reads the first 3 unseal keys from that same file and runs `vault operator unseal` three times automatically.

Confirm it succeeded:

```bash
docker logs vault_init_ams_instance
```

You should see `==> Vault unsealed successfully` (or `==> Vault is already unsealed` on subsequent runs) followed by `==> Done. Vault is ready.`

> `vault-init-keys.json` never leaves the `vault_data` volume automatically — it is the **only** copy of your root token and unseal keys. Back it up per Step 2 before doing anything else.

---

## Step 2 — Retrieve and Secure the Root Token

Read the generated keys file:

```bash
docker exec vault_ams_instance cat /vault/data/vault-init-keys.json
```

This returns JSON with `unseal_keys_b64` (5 keys), `unseal_keys_hex`, and `root_token`.

**Where it's used:**

- **Root token** — only needed for the one-time setup in Steps 4–6 below (enabling the KV engine, writing the policy, creating the AppRole). Copy it into `HASHICORP_VAULT_TOKEN` in `.env.onprem` *temporarily* to bootstrap, or export it in your shell as `VAULT_TOKEN` and never put it in the app's env at all — see the note in Step 7.
- **Unseal keys** — needed any time Vault is sealed and the persisted keys file is unavailable (Step 8).

**Do this immediately:**

1. Copy the entire JSON output to a password manager or offline secure storage. This is the only time the root token and unseal keys are shown in a retrievable form via this workflow.
2. Do not commit it, paste it into chat/tickets, or leave it only inside the container — if the `vault_data` volume is ever deleted, these values are unrecoverable and Vault's data is permanently lost.
3. Treat the root token as break-glass only (see Best Practices in the companion doc). For normal backend operation, use AppRole (Step 6), not the root token.

---

## Step 3 — Log in to the Vault UI

1. Open `http://<host>:8200/ui` in a browser.
2. Auth method: **Token**.
3. Paste the `root_token` value from Step 2.

You can perform Steps 4–5 either from this UI or via CLI — both are shown below.

---

## Step 4 — Enable the KV v2 Secrets Engine (`ams`)

The backend's Vault mount path is hardcoded to `ams` (`backend/settings/base.py` → `HASHICORP_VAULT_MOUNT`). It must be mounted at exactly this path.

**CLI** (run inside the Vault container, or from a host with the `vault` CLI and `VAULT_ADDR`/`VAULT_TOKEN` exported):

```bash
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault secrets enable -path=ams kv-v2
```

Verify:

```bash
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault secrets list
```

**UI:**

1. **Secrets Engines** → **Enable new engine**.
2. Select **KV**, version **2**.
3. Path: `ams`.
4. **Enable Engine**.

---

## Step 5 — Create the ACL Policy (`ams-policy`)

The backend's diagnostic command (`check_hashicorp_vault`) requires exactly these capabilities:

```hcl
# ams-policy.hcl
path "ams/data/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}

path "ams/metadata/*" {
  capabilities = ["read", "list", "delete"]
}
```

**CLI:**

```bash
docker cp ams-policy.hcl vault_ams_instance:/tmp/ams-policy.hcl
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault policy write ams-policy /tmp/ams-policy.hcl
```

**UI:**

1. **Policies** → **ACL Policies** → **Create ACL policy**.
2. Name: `ams-policy`.
3. Paste the HCL above into the policy editor.
4. **Create Policy**.

---

## Step 6 — AppRole Setup (Recommended Auth Method for the Backend)

Use AppRole instead of the root token for the running backend/worker/scheduler. `role_id` + `secret_id` are set as `HASHICORP_VAULT_ROLE_ID` / `HASHICORP_VAULT_SECRET_ID` and take effect only when `HASHICORP_VAULT_TOKEN` is left blank (`apps/core/infrastructure/registry.py` prefers the static token when set).

Run these against the `vault_ams_instance` container with `VAULT_TOKEN=<root_token>` exported:

```bash
# 1. Enable the AppRole auth method (one-time)
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault auth enable approle

# 2. Create the backend role, bound to ams-policy
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault write auth/approle/role/ams-role \
    token_policies="ams-policy" \
    period=4h \
    secret_id_num_uses=0

# 3. Read the RoleID (stable — read once, store it)
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault read -field=role_id auth/approle/role/ams-role/role-id

# 4. Generate a SecretID (treat like a password — rotate periodically)
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault write -field=secret_id -f auth/approle/role/ams-role/secret-id
```

`period=4h` makes the token periodic and renewable — the backend auto-renews it before expiry (`HashiCorpVaultBackend`, `_token_period`), so it never has to re-authenticate as long as the process stays up.

Optional manual login test:

```bash
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault write auth/approle/login \
    role_id=<ROLE_ID> \
    secret_id=<SECRET_ID>
```

---

## Step 7 — Wire Credentials into the Backend (`.env.onprem`)

All Vault app-level settings live in `backend/.env.onprem` (copied from `backend/.env.example` / see also root `.env.onprem.example`). Required regardless of auth mode:

```bash
INFRA_PROVIDER=onpremise
HASHICORP_VAULT_URL=http://vault_ams_instance:8200
```

Then pick **one** auth mode:

**Option A — AppRole (recommended, use for anything beyond local testing)**

```bash
HASHICORP_VAULT_ROLE_ID=<role_id from Step 6.3>
HASHICORP_VAULT_SECRET_ID=<secret_id from Step 6.4>
HASHICORP_VAULT_TOKEN=
```

**Option B — Static root token (dev/CI only — no auto-renewal, full permissions)**

```bash
HASHICORP_VAULT_TOKEN=<root_token from Step 2>
HASHICORP_VAULT_ROLE_ID=
HASHICORP_VAULT_SECRET_ID=
```

`registry.py` checks `HASHICORP_VAULT_TOKEN` first — if it's non-empty, AppRole values are ignored. Never leave the root token set here past initial bring-up.

Apply the change:

```bash
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

(`env_file` values are only read at container start, so a restart is required after every credential change.)

---

## Step 8 — Unsealing Vault After a Restart

Vault re-seals itself every time the `vault` container process restarts (this is expected Vault behavior, not a bug). What you need to run depends on *how* it restarted:

**Full stack restart** (`docker compose -f docker-compose.onprem.yml up -d` / a host reboot that brings the whole stack back up):
`vault-init` runs again automatically as part of the compose dependency graph and re-unseals using the keys already stored in the `vault_data` volume — no manual action needed. Confirm with `docker logs vault_init_ams_instance`.

**Only the `vault` service was restarted** (`docker compose restart vault`, `docker restart vault_ams_instance`, or the container crashed and was restarted by `restart: unless-stopped`):
`vault-init` does **not** re-run automatically in this case (it's not part of a targeted `restart`). Re-run it manually — it's idempotent and safe to run any time:

```bash
docker compose -f docker-compose.onprem.yml run --rm vault-init
```

**Keys file lost / manual unseal needed** (e.g. `vault_data` volume was recreated but you have the keys backed up from Step 2):

```bash
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault operator unseal <UNSEAL_KEY_1>
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault operator unseal <UNSEAL_KEY_2>
docker exec -e VAULT_TOKEN=<root_token> vault_ams_instance vault operator unseal <UNSEAL_KEY_3>
```

Check status any time with:

```bash
docker exec vault_ams_instance vault status
```

`Sealed: false` and `Initialized: true` means Vault is ready to serve requests.

---

## Step 9 — Verify the Integration

Run the built-in diagnostic from the backend container — it exercises auth, capability checks, CRUD, versioning, listing, and token renewal end-to-end:

```bash
docker exec backend_ams_instance python manage.py check_hashicorp_vault
```

A clean run ends with `PASSED  N / N checks`. If capability checks fail, the command prints the exact `vault policy write` / `vault write auth/approle/role/...` commands needed to fix it.

---

## Security Notes

- Never use the root token for the running application — it bypasses `ams-policy` entirely and has no expiry. Use it only for the one-time setup above.
- Store the unseal keys and root token from Step 2 outside the Docker host (password manager, offline vault, or split among multiple key holders per Shamir's Secret Sharing — the default 5-share/3-threshold split already supports this if you distribute shares to different people).
- Rotate the AppRole `SecretID` periodically; see the **AppRole Credential Management** and **Production Emergency Playbook** sections in [`backend/docs/onprem_hashicorp_vault_setup.md`](../onprem_hashicorp_vault_setup.md) for rotation and incident-response commands.
