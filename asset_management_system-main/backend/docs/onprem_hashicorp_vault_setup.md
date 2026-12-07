# HashiCorp Vault -- AMS Setup Guide

## Overview

This document describes:

-   Vault concepts
-   KV v2 secrets engine (`ams`)
-   ACL policy (`ams-policy`)
-   AppRole authentication
-   Token flow
-   Common Vault commands
-   Python backend examples (`hvac`)

------------------------------------------------------------------------

# Architecture

``` text
                 +----------------------+
                 |   AMS Backend        |
                 +----------------------+
                           |
                  RoleID + SecretID
                           |
                           v
                  +----------------------+
                  | HashiCorp Vault      |
                  | AppRole Auth         |
                  +----------------------+
                           |
                 Issues short-lived token
                           |
                           v
                  +----------------------+
                  | KV v2 Engine (ams/)  |
                  +----------------------+
                           |
         ----------------------------------------
         |                  |                  |
    database            smtp             auth0
```

------------------------------------------------------------------------

# Terminology

  Item             Description
  ---------------- ---------------------------------------
  Secrets Engine   Plugin used to store/generate secrets
  KV v2            Versioned key/value secrets engine
  Mount Path       Path where engine is mounted (`ams/`)
  Secret Path      Example: `ams/database`
  Policy           ACL permissions
  Token            Identity carrying policies
  AppRole          Machine-to-machine authentication

------------------------------------------------------------------------

# Enable KV v2

``` bash
vault secrets enable -path=ams kv-v2
```

Verify

``` bash
vault secrets list
```

------------------------------------------------------------------------

# Secret Operations

Create

``` bash
vault kv put ams/database \
    username=postgres \
    password=secret
```

Read latest

``` bash
vault kv get ams/database
```

Read version 1

``` bash
vault kv get -version=1 ams/database
```

List

``` bash
vault kv list ams/
```

Delete latest

``` bash
vault kv delete ams/database
```

Undelete

``` bash
vault kv undelete -versions=2 ams/database
```

Destroy permanently

``` bash
vault kv destroy -versions=1 ams/database
```

Metadata

``` bash
vault kv metadata get ams/database
```

------------------------------------------------------------------------

# ACL Policy

Create `ams-policy.hcl`

``` hcl
path "ams/data/*" {
  capabilities = [
    "create",
    "read",
    "update",
    "delete",
    "list"
  ]
}

path "ams/metadata/*" {
  capabilities = [
    "create",
    "read",
    "update",
    "delete",
    "list"
  ]
}
```

Upload

``` bash
vault policy write ams-policy ams-policy.hcl
```

------------------------------------------------------------------------

# Token

Create token

``` bash
vault token create -policy=ams-policy
```

Lookup

``` bash
vault token lookup
```

Renew

``` bash
vault token renew
```

Capabilities

``` bash
vault token capabilities ams/data/database
```

------------------------------------------------------------------------

# AppRole Setup

Enable

``` bash
vault auth enable approle
```

Create role

``` bash
vault write auth/approle/role/ams-backend \
    token_policies="ams-policy" \
    token_ttl=24h \
    token_max_ttl=720h
```

Read RoleID

``` bash
vault read auth/approle/role/ams-backend/role-id
```

Generate SecretID

``` bash
vault write -f auth/approle/role/ams-backend/secret-id
```

Login

``` bash
vault write auth/approle/login \
    role_id=<ROLE_ID> \
    secret_id=<SECRET_ID>
```

------------------------------------------------------------------------

# Authentication Flow

``` text
AMS Backend
     |
RoleID + SecretID
     |
     v
HashiCorp Vault
     |
Validate AppRole
     |
Generate Renewable Token
     |
     v
Token
     |
Read ams/data/*
```

------------------------------------------------------------------------

# Secret Version Flow

``` text
Version1
   |
update
   |
Version2
   |
update
   |
Version3
```

Retrieve

``` bash
vault kv get -version=2 ams/database
```

------------------------------------------------------------------------

# Python Example

Install

``` bash
pip install hvac
```

``` python
import hvac

client = hvac.Client(url="http://localhost:8200")

login = client.auth.approle.login(
    role_id="ROLE_ID",
    secret_id="SECRET_ID"
)

client.token = login["auth"]["client_token"]

secret = client.secrets.kv.v2.read_secret_version(
    mount_point="ams",
    path="database"
)

print(secret["data"]["data"])
```

Renew

``` python
client.auth.token.renew_self()
```

Write

``` python
client.secrets.kv.v2.create_or_update_secret(
    mount_point="ams",
    path="database",
    secret={
        "username":"postgres",
        "password":"secret"
    }
)
```

------------------------------------------------------------------------

# Recommended Production Flow

``` text
+----------------+
| AMS Backend    |
+----------------+
        |
        v
 AppRole Login
        |
        v
 Renewable Token
        |
        v
 Read ams/*
        |
 periodic renew_self()
        |
        v
 Continuous access
```

------------------------------------------------------------------------

# Best Practices

-   Never use the root token in applications.
-   Use AppRole for backend services.
-   Use short-lived renewable tokens.
-   Limit access through ACL policies.
-   Organize secrets under logical paths.
-   Store RoleID/SecretID securely.
-   Rotate SecretIDs periodically.
-   Prefer Vault Agent for large deployments.

------------------------------------------------------------------------

# Command Prerequisites

Set these shell variables once before running any commands below.

``` bash
export VAULT_ADDR=http://vault_ams_instance:8200
export VAULT_TOKEN=<root-or-admin-token>

# If using a self-signed TLS certificate:
# export VAULT_SKIP_VERIFY=true

# Shortcut: read root token from the init file (dev/on-prem only)
export VAULT_TOKEN=$(docker exec vault_ams_instance \
  sh -c 'grep -oE "\"root_token\":\"[^\"]+\"" /vault/data/vault-init-keys.json | cut -d"\"" -f4')
```

------------------------------------------------------------------------

# Token Management

## Lookup

``` bash
vault token lookup                          # current token
vault token lookup <TOKEN>                  # specific token by value
vault token lookup -accessor <ACCESSOR>     # by accessor — safer, no token value exposed
```

## Renew

``` bash
vault token renew                           # renew current token
vault token renew -increment=4h             # extend by explicit amount
vault token renew <TOKEN>                   # renew a specific token
```

## Revoke

``` bash
vault token revoke <TOKEN>                  # revoke by value (+ all child tokens)
vault token revoke -accessor <ACCESSOR>     # revoke by accessor (preferred)
vault token revoke -self                    # revoke the token you are currently using
vault token revoke -mode=orphan <TOKEN>     # revoke token, keep its children alive
vault token revoke -mode=path auth/approle/login/   # revoke ALL tokens from AppRole login
```

## List all accessors (admin)

``` bash
vault list auth/token/accessors
```

------------------------------------------------------------------------

# AppRole Credential Management

## Inspect the role

``` bash
vault read auth/approle/role/ams-role
```

## List SecretID accessors

``` bash
vault list auth/approle/role/ams-role/secret-id
```

## Look up one SecretID by accessor

``` bash
vault write auth/approle/role/ams-role/secret-id-accessor/lookup \
    secret_id_accessor=<ACCESSOR>
```

## Revoke one SecretID by accessor (preferred in production)

``` bash
vault write auth/approle/role/ams-role/secret-id-accessor/destroy \
    secret_id_accessor=<ACCESSOR>
```

## Revoke one SecretID by value

``` bash
vault write auth/approle/role/ams-role/secret-id/destroy \
    secret_id=<SECRET_ID>
```

## Generate a fresh SecretID (periodic rotation)

``` bash
vault write -f auth/approle/role/ams-role/secret-id
# Copy the secret_id value → update HASHICORP_VAULT_SECRET_ID in .env
# Then restart: docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

## Revoke ALL SecretIDs and recreate the role (nuclear rotation)

``` bash
vault delete auth/approle/role/ams-role
vault write auth/approle/role/ams-role \
    token_policies="ams-policy" \
    period=4h \
    secret_id_num_uses=0
vault read  -field=role_id    auth/approle/role/ams-role/role-id
vault write -field=secret_id -f auth/approle/role/ams-role/secret-id
# Update both HASHICORP_VAULT_ROLE_ID and HASHICORP_VAULT_SECRET_ID in .env, then restart
```

## Rotate RoleID (if compromised)

RoleID rotation requires destroying and recreating the role (same as nuclear rotation above).
The RoleID is a stable identifier; rotation invalidates all existing SecretIDs too.

------------------------------------------------------------------------

# Policy Management

## Read the current policy

``` bash
vault policy read ams-policy
```

## Update ams-policy inline

``` bash
vault policy write ams-policy - << 'POLICY'
path "ams/data/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
path "ams/metadata/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
POLICY
```

## Check what a token can do on a specific path

``` bash
vault token capabilities ams/data/database           # current token
vault token capabilities <TOKEN> ams/data/database   # specific token
vault read sys/capabilities-self paths=ams/data/*    # via API (matches backend check)
```

------------------------------------------------------------------------

# Production Emergency Playbook

## Scenario 1 — Active token leaked (e.g. appeared in application logs)

``` bash
# Revoke immediately using the accessor from audit logs / backend logs.
# No need to know the token value — accessor is enough.
vault token revoke -accessor <ACCESSOR>

# Force backend to re-authenticate and get a fresh token
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

## Scenario 2 — SecretID leaked (e.g. committed to git)

``` bash
# 1. Revoke the leaked SecretID by its accessor
vault write auth/approle/role/ams-role/secret-id-accessor/destroy \
    secret_id_accessor=<LEAKED_ACCESSOR>

# 2. Generate a replacement
NEW_SECRET=$(vault write -field=secret_id -f auth/approle/role/ams-role/secret-id)
echo "New SecretID: $NEW_SECRET"

# 3. Update .env and restart
#    HASHICORP_VAULT_SECRET_ID=<NEW_SECRET>
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

## Scenario 3 — Scheduled full credential rotation

``` bash
# 1. Generate new SecretID (keep RoleID unless it is also compromised)
NEW_SECRET=$(vault write -field=secret_id -f auth/approle/role/ams-role/secret-id)

# 2. Update .env with NEW_SECRET and rolling-restart the backend
docker compose -f docker-compose.onprem.yml restart backend worker scheduler

# 3. After confirming the backend is healthy, destroy the old SecretID
vault write auth/approle/role/ams-role/secret-id-accessor/destroy \
    secret_id_accessor=<OLD_ACCESSOR>
```

## Scenario 4 — Vault sealed after server reboot

``` bash
# 1. Check seal state
vault status

# 2. Unseal — repeat until threshold is met (default 3 of 5)
vault operator unseal <UNSEAL_KEY_1>
vault operator unseal <UNSEAL_KEY_2>
vault operator unseal <UNSEAL_KEY_3>

# 3. Confirm unsealed
vault status   # Sealed: false

# 4. Restart backend so it can re-authenticate
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

## Scenario 5 — Backend gets "permission denied" on all requests

``` bash
# 1. Get the accessor from the backend container logs, then inspect the token
vault token lookup -accessor <ACCESSOR>
# Check 'policies' field — if ams-policy is missing, the role policy assignment is wrong

# 2. Verify the policy still covers ams/data/*
vault policy read ams-policy

# 3. Re-attach policy to role if needed
vault write auth/approle/role/ams-role token_policies="ams-policy"

# 4. Restart backend to re-authenticate with the updated role
docker compose -f docker-compose.onprem.yml restart backend

# 5. Run the built-in diagnostic
docker exec ams_backend python manage.py check_hashicorp_vault
```

------------------------------------------------------------------------

# Production Health & Snapshot Commands

## Health check

``` bash
vault status          # shows: initialized, sealed, standby, version, cluster
vault operator members   # HA cluster membership (single-node: shows self)
```

## Inventory

``` bash
vault secrets list    # mounted secrets engines
vault auth list       # enabled auth methods
vault policy list     # all ACL policies
vault audit list      # enabled audit devices
```

## Backup (Raft storage)

``` bash
# Save snapshot to a local file
vault operator raft snapshot save vault-backup-$(date +%Y%m%d-%H%M%S).snap

# Verify snapshot is valid
vault operator raft snapshot inspect vault-backup-20260624-143000.snap
```

## Restore from snapshot

``` bash
# WARNING: this replaces ALL Vault data. Vault must be unsealed first.
vault operator raft snapshot restore vault-backup-20260624-143000.snap
```

## HA failover (step down current leader)

``` bash
vault operator step-down
```

------------------------------------------------------------------------

# Audit Log

## Enable file-based audit

``` bash
vault audit enable file file_path=/vault/logs/audit.log
```

## List active audit devices

``` bash
vault audit list
```

## Read recent audit entries

``` bash
# From the host, via docker exec
docker exec vault_ams_instance sh -c \
    'tail -n 50 /vault/logs/audit.log' | python3 -m json.tool

# Filter for a specific token accessor
docker exec vault_ams_instance sh -c \
    'grep "<ACCESSOR>" /vault/logs/audit.log | tail -20' | python3 -m json.tool

# Filter only error responses
docker exec vault_ams_instance sh -c \
    'grep "\"type\":\"response\"" /vault/logs/audit.log | \
     python3 -c "import sys,json; [print(json.dumps(json.loads(l), indent=2)) \
     for l in sys.stdin if json.loads(l).get(\"response\",{}).get(\"status_code\",200) >= 400]"'
```

------------------------------------------------------------------------

# Debug Commands

## Inspect AppRole role config

``` bash
vault read auth/approle/role/ams-role
# Fields to check: token_policies, period, secret_id_num_uses, secret_id_ttl
```

## Test AppRole login manually

``` bash
vault write auth/approle/login \
    role_id=<ROLE_ID> \
    secret_id=<SECRET_ID>
# On success: shows client_token, policies, lease_duration, renewable
```

## Decode a token (no revocation)

``` bash
vault token lookup <TOKEN>
# Key fields: policies, expire_time, creation_time, accessor, renewable, period, ttl
```

## List all active AppRole login leases

``` bash
vault list sys/leases/lookup/auth/approle/login/
```

## Renew a specific lease by ID

``` bash
vault lease renew auth/approle/login/<LEASE_ID>
```

## Revoke a specific lease

``` bash
vault lease revoke auth/approle/login/<LEASE_ID>
```

## Check secret metadata (versions, deletion, destroy state)

``` bash
vault kv metadata get ams/database
# Shows all version numbers, created_time, deletion_time, destroyed flag
```

## Check KV v2 engine config (max versions, delete on destroy)

``` bash
vault read ams/config
```

## Run the AMS built-in diagnostic

``` bash
# From host
docker exec ams_backend python manage.py check_hashicorp_vault

# With custom mount or prefix
docker exec ams_backend python manage.py check_hashicorp_vault \
    --vault-addr http://vault_ams_instance:8200 \
    --mount-path ams \
    --test-prefix diag-run1 \
    --skip-cleanup
```
