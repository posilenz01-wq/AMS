# MinIO Initial Setup — On-Premises AMS

This guide covers the complete MinIO configuration for the AMS on-premises deployment: environment variables, container bring-up, root credential rotation, manual bucket creation, IAM identity/policy management, bucket policies, backend integration, and monitoring/logs.

> **Read this first — current integration status.** Unlike Vault and Authentik (which are fully wired end-to-end), MinIO today is provisioned by `docker-compose.onprem.yml` but **not yet consumed by the Django application**. The container boots, health-checks pass, and an `mc` alias is configured automatically — but no bucket is created, no scoped service account is issued, and the `MinIOStorageBackend` code path is intentionally disabled in `apps/core/storage/manager.py`. See [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you) before you assume `USE_S3=true` alone makes uploads flow through MinIO. This doc documents the **infrastructure exactly as it exists today** and gives you the exact manual steps to complete the picture.

> **Just need the concrete IAM user / policy / access-key setup for this deployment?** Skip straight to [AMS Setup](#ams-setup).

---

## AMS Setup

This is the concrete, opinionated MinIO identity configuration this deployment uses — one IAM user, one policy, access keys minted under that user. The rest of this document (Overview, Prerequisites, Steps 1–9) explains the general MinIO mechanics; this section is what to actually run for AMS.

| Object | Name | Purpose |
|---|---|---|
| IAM user | `ams-backend` | Application identity used by the Django backend/worker/scheduler |
| Policy | `ams-policy` | Attached to `ams-backend` — full bucket admin + full object access, scoped to buckets prefixed `ams` |
| Access key | `ams-backend-svc` | Minted under `ams-backend`; the actual credential pair used in env vars |

### 1. Create the IAM user

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user add ams_minio ams-backend '<a-strong-password>'
"
```

(Substitute your rotated root password from Step 4 if you've already changed it.) The password set here only matters if someone logs into the MinIO Console directly as `ams-backend` — the backend itself authenticates with the access key from Step 3 below, not this password.

### 2. Create and attach the policy — `ams-policy`

The policy grants exactly two things, both scoped to buckets whose name starts with `ams`, covering every MinIO capability category **except bucket policy management** (kept minimal/explicit, not wildcarded) **and replication** (not applicable — this is a single-node deployment with no replication targets):

- **Full bucket-level administration** — create/delete/list buckets, versioning, tagging, lifecycle, encryption, notification, and object-lock configuration.
- **Full object-level access** — get/put/delete/list objects and their tags/retention/legal-hold, multipart uploads, governance-retention bypass, and restore.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AmsAccountLevelDiscovery",
      "Effect": "Allow",
      "Action": [
        "s3:ListAllMyBuckets",
        "s3:GetBucketLocation"
      ],
      "Resource": ["arn:aws:s3:::*"]
    },
    {
      "Sid": "AmsBucketManagement",
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket",
        "s3:DeleteBucket",
        "s3:ListBucket",
        "s3:ListBucketVersions",
        "s3:ListBucketMultipartUploads",
        "s3:GetBucketPolicy",
        "s3:PutBucketPolicy",
        "s3:DeleteBucketPolicy",
        "s3:GetBucketVersioning",
        "s3:PutBucketVersioning",
        "s3:GetBucketTagging",
        "s3:PutBucketTagging",
        "s3:GetLifecycleConfiguration",
        "s3:PutLifecycleConfiguration",
        "s3:GetEncryptionConfiguration",
        "s3:PutEncryptionConfiguration",
        "s3:GetBucketNotification",
        "s3:PutBucketNotification",
        "s3:GetBucketObjectLockConfiguration",
        "s3:PutBucketObjectLockConfiguration"
      ],
      "Resource": ["arn:aws:s3:::ams*"]
    },
    {
      "Sid": "AmsFullObjectAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject*",
        "s3:PutObject*",
        "s3:DeleteObject*",
        "s3:AbortMultipartUpload",
        "s3:ListMultipartUploadParts",
        "s3:BypassGovernanceRetention",
        "s3:RestoreObject"
      ],
      "Resource": ["arn:aws:s3:::ams*/*"]
    }
  ]
}
```

> **Why the trailing `*` on `GetObject`/`PutObject`/`DeleteObject`:** MinIO's IAM engine supports wildcards in the *action* name, not just the resource — `s3:PutObject*` matches `PutObject`, `PutObjectTagging`, `PutObjectRetention`, `PutObjectLegalHold`, etc. An earlier, itemized revision of this policy (`GetObject`, `PutObject`, `DeleteObject`, `GetObjectVersion`, `DeleteObjectVersion` only) covered every method `MinIOStorageBackend` and `check_minio` exercised directly, but left out the tagging/retention/legal-hold actions that the **MinIO Console** UI uses for its "Edit Metadata" and "Anonymous Access" buttons — those appeared permanently greyed out under the old policy even though the identity was otherwise fully scoped and working. The wildcard forms give genuinely full object-level access — get/put/delete anything about an object — for any `ams*`-prefixed bucket.
>
> **Why bucket-level tagging/lifecycle/encryption/notification/object-lock actions are itemized rather than wildcarded:** unlike the object-level actions above, there's no single `s3:*Bucket*` wildcard that cleanly covers only these categories without also re-including `PutBucketPolicy`-style actions — so each is listed explicitly. `check_minio` exercises every one of them (create/read/delete round trips) against the ephemeral test bucket.
>
> **What's deliberately excluded:** replication actions (`s3:GetReplicationConfiguration`/`s3:PutReplicationConfiguration`/`s3:DeleteReplicationConfiguration`) are not granted — this on-prem stack is a single MinIO node with no replication target configured, so they'd be dead permissions. Bucket-policy actions (`s3:GetBucketPolicy`/`s3:PutBucketPolicy`/`s3:DeleteBucketPolicy`) stay as the three explicit actions already present, not expanded further (e.g. no `s3:GetBucketPolicyStatus`), since those three are sufficient for both application use and the Console's Anonymous Access feature.
>
> **Encryption note:** `s3:PutEncryptionConfiguration`/`s3:GetEncryptionConfiguration` are granted, but actually enabling SSE additionally requires a KMS backend configured on the MinIO server itself (`docker-compose.onprem.yml` does not configure one) — without it, `set_bucket_encryption` fails with `NotImplemented: Server side encryption specified but KMS is not configured` even with the correct IAM grant. `check_minio` detects this exact error and reports it as a warning (permission confirmed, feature unavailable) rather than a failure.

> **Why `s3:ListAllMyBuckets`/`s3:GetBucketLocation` sit at `Resource: "arn:aws:s3:::*"`:** these two actions operate at the account level, not the bucket level — the S3 permission model has no way to restrict *which* bucket names an account-level "list my buckets" call can see. Granting them at `*` only lets `ams-backend` see that other buckets *exist by name*; it grants zero read/write/delete capability outside `ams*` — that's enforced entirely by the two statements below.
>
> **Why `ams*` and not `ams-*`:** the S3 `Resource` ARN match is a plain string-prefix wildcard, not a delimiter-aware path match. `ams*` matches `ams-assets`, `ams-uploads`, `amsexports`, etc. — any current or future AMS bucket — without a policy edit every time a new one is added. It will **not** match unrelated buckets on the same cluster, such as `harbor-backups` from the separate Kubernetes on-prem POC track (see [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you), item 7).

Create the policy file, register it, and attach it to the user:

```bash
cat > /tmp/ams-policy.json <<'EOF'
{ ...paste the JSON above... }
EOF

docker run --rm --network ams_onprem_network -v /tmp/ams-policy.json:/tmp/ams-policy.json minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin policy create ams_minio ams-policy /tmp/ams-policy.json &&
  mc admin policy attach ams_minio ams-policy --user ams-backend
"
```

Verify:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user info ams_minio ams-backend
"
```

**Console equivalent:**

1. **Identity → Users → Create User** — Name: `ams-backend`, set a password.
2. **Policies → Create Policy** — Name: `ams-policy`, paste the JSON above, **Save**.
3. Back on the `ams-backend` user's detail page → **Policies** tab → **Attach Policies** → select `ams-policy`.

### 3. Create the Access Key (under `ams-backend`)

Access keys are minted **under** the IAM user, not the other way around — `ams-backend` is the identity; the access key/secret pair below is one set of long-lived credentials attached to it. You can hold several at once and rotate independently (see Step 5's "Key rotation" section).

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user svcacct add ams_minio ams-backend --name ams-backend-svc
"
```

This prints an `Access Key` / `Secret Key` pair that automatically inherits `ams-policy` (it's scoped to the `ams-backend` user). Copy both values immediately — the secret is not retrievable again afterward.

**Console equivalent:** open the `ams-backend` user's detail page → **Access Keys** tab *(this is the same object `mc` calls a "service account" — the Console UI labels it "Access Keys")* → **Create access key** → copy the pair shown.

### 4. Wire the Access Key into the Stack

MinIO credentials for this stack live in `docker-compose.onprem.yml`, **not** `.env.onprem` — see [Environment Variables](#environment-variables) below for the full explanation of why. Update the `x-backend-infra-env` anchor:

```yaml
# docker-compose.onprem.yml, lines 79-80
AWS_ACCESS_KEY_ID: <access key from Step 3>
AWS_SECRET_ACCESS_KEY: <secret key from Step 3>
```

Do **not** add these to `.env.onprem` / `.env.onprem.example` — that file is reserved for application-level config only, and even if you added matching keys there, the compose file's anchor values override them for `backend`, `worker`, and `scheduler` (`docker-compose.onprem.yml:67-68`).

Apply the change:

```bash
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

After this, `ams-backend`'s scoped access key — not the MinIO root user — is what the backend authenticates with.

### 5. Verify With the Diagnostic Command

Once the bucket, policy, and access key are in place, run the built-in diagnostic — it exercises the entire surface above end-to-end (env check, connectivity, bucket lifecycle, bucket tagging/lifecycle/encryption/notification, object CRUD and tagging, presigned URL round-trips, the public/private policy toggle, object lock/retention/legal-hold/governance-bypass, and a live least-privilege boundary test) rather than relying on manual `mc` commands:

```bash
docker exec backend_ams_instance python manage.py check_minio
```

A clean run against a correctly-configured stack ends with `PASSED N / N checks`. It also instantiates `MinIOStorageBackend` directly and smoke-tests its methods (`save`/`open`/`exists`/`get_signed_url`/`get_public_url`/etc.) — this now succeeds because `apps/core/storage/minio_backend.py` was fixed alongside this command (see the Overview table below).

Two flags matter for repeated or careful runs:

- `--skip-negative-test` — skip the boundary test that deliberately tries to create a non-`ams`-prefixed bucket. It auto-skips anyway (with a warning) if it detects you're still running as the MinIO root user (`AWS_ACCESS_KEY_ID=ams_minio`), since root bypasses all policy scoping by design.
- `--skip-cleanup` — keep the ephemeral `ams-check-*` test bucket after the run, for manual inspection.

---

## Overview

| Item | Value |
|------|-------|
| MinIO server image | `minio/minio:RELEASE.2024-12-13T22-19-12Z` |
| MinIO client (`mc`) image | `minio/mc:latest` (used only by the one-shot `minio-init` container) |
| Container name (server) | `minio_ams_instance` |
| Container name (init) | `minio_init_ams_instance` |
| API endpoint (host) | `http://<host>:9000` |
| API endpoint (internal, used by backend) | `http://minio:9000` |
| Console (Web UI) | `http://<host>:9001` |
| Data volume | `minio_data` (mounted at `/data`) |
| TLS | Not configured — API and Console are plain HTTP on the Docker network |
| Root user | `ams_minio` (`MINIO_ROOT_USER`) |
| Backend IAM identity | `ams-backend` user + `ams-policy` policy — see [AMS Setup](#ams-setup) |
| Intended app bucket | `ams-assets` (`AWS_STORAGE_BUCKET_NAME`) — **not auto-created**, see Step 3 |
| Backend storage driver | `django-storages` (`storages.backends.s3boto3.S3Boto3Storage`) in `settings/production.py`; **not wired** in `settings/development.py`, which is what the on-prem Docker build actually uses (see [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you)) |
| App-level backend class | `apps/core/storage/minio_backend.py` → `MinIOStorageBackend` — instantiable and fully functional (see [`check_minio`](#5-verify-with-the-diagnostic-command)), but still deliberately commented out of `StorageManager.BACKENDS` pending the separate per-tenant wiring gap (see [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you), item 4) |

---

## Prerequisites

- Docker Compose stack is up: `docker compose -f docker-compose.onprem.yml up -d`
- `minio_ams_instance` is healthy: `docker ps` shows `(healthy)`
- `.env.onprem` exists (copied from `.env.onprem.example`) — note that MinIO credentials are **not** read from this file; see [Environment Variables](#environment-variables) below.
- `curl` or the `mc` CLI available on your workstation (optional, for verification outside the container)

---

## Environment Variables

Unlike Vault and Authentik, **all MinIO/S3 environment variables live directly in `docker-compose.onprem.yml`**, not in `.env.onprem`/`.env.onprem.example`. The root of the compose file explains why:

```yaml
# This file contains ONLY application-level configuration.
# All infrastructure variables (DB credentials, Redis URLs, MinIO credentials,
# S3 endpoint, Vault address) are defined directly in docker-compose.onprem.yml.
```

### Root credential anchor (`docker-compose.onprem.yml:47-49`)

```yaml
# MinIO object storage
x-minio-creds: &minio-creds
  MINIO_ROOT_USER: ams_minio
  MINIO_ROOT_PASSWORD: changeme_minio_password   # CHANGE BEFORE DEPLOYMENT
```

This anchor (`*minio-creds`) is reused by both the `minio` server service and the `minio-init` one-shot container, so the root user/password only needs to be edited in one place.

### App-facing variables injected into `backend` / `worker` / `scheduler` (`docker-compose.onprem.yml:69-81`)

```yaml
x-backend-infra-env: &backend-infra-env
  # ---- MinIO / S3 (must match minio service above) ----
  USE_S3: "true"
  AWS_S3_ENDPOINT_URL: http://minio:9000
  AWS_S3_REGION_NAME: us-east-1
  AWS_STORAGE_BUCKET_NAME: ams-assets
  AWS_ACCESS_KEY_ID: ams_minio
  AWS_SECRET_ACCESS_KEY: changeme_minio_password
  INFRA_PROVIDER: onpremise
```

| Variable | Purpose | Default in this file |
|----------|---------|-----------------------|
| `USE_S3` | Gate that turns on the S3/MinIO media-storage branch in `settings/production.py` | `"true"` |
| `AWS_S3_ENDPOINT_URL` | MinIO API endpoint, internal Docker DNS name | `http://minio:9000` |
| `AWS_S3_REGION_NAME` | Region label — MinIO ignores the value but `django-storages`/`boto3` require one to be set | `us-east-1` |
| `AWS_STORAGE_BUCKET_NAME` | Bucket the app will read/write | `ams-assets` |
| `AWS_ACCESS_KEY_ID` | Currently set to the **MinIO root user** — replace with the `ams-backend` scoped access key from [AMS Setup](#ams-setup) | `ams_minio` |
| `AWS_SECRET_ACCESS_KEY` | Currently the **MinIO root password** — replace alongside the access key (see [AMS Setup](#ams-setup)) | `changeme_minio_password` |
| `INFRA_PROVIDER` | Selects on-prem auth middleware (Authentik) elsewhere in `settings/base.py`; has no effect on storage selection today | `onpremise` |

These `x-backend-infra-env` values **override** any matching keys from `env_file: .env.onprem` for the `backend`, `worker`, and `scheduler` services (comment at `docker-compose.onprem.yml:67-68`) — so even if you add `AWS_*` values to `.env.onprem`, the compose-file anchor wins. To change them, edit the anchor block directly.

> Every variable above is passed through as-is by Docker Compose — none are interpolated from `.env.onprem`. If you rotate the root password (Step 4) or generate a scoped key (Step 5), you must edit these lines in `docker-compose.onprem.yml` and restart the affected services.

### Legacy/cloud variables (not used by the on-prem stack)

`backend/.env.example` (the generic, cloud-oriented template — not `.env.onprem.example`) defines an older, parallel AWS S3 shape used by `backend/settings/s3_storage.py`, which is **not imported anywhere** and is effectively dead code:

```bash
# AWS S3 settings (for production)
USE_S3=False
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_STORAGE_BUCKET_NAME=your-bucket-name
AWS_S3_REGION_NAME=us-east-1
```

`s3_storage.py` actually reads `AWS_ACCESS_KEY`/`AWS_SECRET_KEY` (no `_ID`, no `_ACCESS_` in the secret name) — a different, inconsistent naming scheme from the compose file's `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`. Ignore this file for on-prem work; it predates the MinIO integration and is not on any active settings import chain.

---

## Step 1 — Bring Up the MinIO Container

```bash
docker compose -f docker-compose.onprem.yml up -d minio
```

Service definition (`docker-compose.onprem.yml:161-180`):

```yaml
minio:
  image: minio/minio:RELEASE.2024-12-13T22-19-12Z
  container_name: minio_ams_instance
  restart: unless-stopped
  command: server /data --console-address ":9001"
  environment:
    <<: *minio-creds
  volumes:
    - minio_data:/data
  ports:
    - "9000:9000"
    - "9001:9001"
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/ready"]
    interval: 30s
    timeout: 20s
    retries: 3
    start_period: 30s
  networks:
    - ams_onprem_network
```

Confirm it's healthy:

```bash
docker ps --filter name=minio_ams_instance
docker exec minio_ams_instance curl -f http://localhost:9000/minio/health/ready
```

### Automatic `minio-init` step

A one-shot init container runs automatically once `minio` reports healthy (`docker-compose.onprem.yml:266-281`):

```yaml
minio-init:
  image: minio/mc:latest
  container_name: minio_init_ams_instance
  restart: "no"
  depends_on:
    minio:
      condition: service_healthy
  entrypoint: >
    /bin/sh -c "
      mc alias set ams_minio http://minio:9000 $${MINIO_ROOT_USER} $${MINIO_ROOT_PASSWORD} &&
      echo 'MinIO alias configured'
    "
  environment:
    <<: *minio-creds
  networks:
    - ams_onprem_network
```

Check it ran:

```bash
docker logs minio_init_ams_instance
```

You should see `MinIO alias configured`.

> **This is the only automatic step.** `minio-init` configures an `mc` alias inside its own (ephemeral) container and then exits — it does **not** create a bucket, does not create an IAM user/policy, and leaves no lasting state (the container is torn down after exit; the alias dies with it). Everything from Step 2 onward is a manual, one-time task you perform yourself, same as the compose file's own header comment says:
>
> ```
> #   MinIO    → http://<host>:9001  → create service account, update AWS_* in .env.onprem
> ```

---

## Step 2 — Log in to the MinIO Console

1. Open `http://<host>:9001` in a browser.
2. **Username**: `ams_minio` (`MINIO_ROOT_USER`)
3. **Password**: `changeme_minio_password` (`MINIO_ROOT_PASSWORD`) — or whatever you changed it to in Step 4.

You can perform every remaining step from this UI, or via the `mc` CLI run inside the container (examples given for both).

---

## Step 3 — Manual Bucket Creation

The bucket named by `AWS_STORAGE_BUCKET_NAME` (`ams-assets` by default) does not exist until you create it.

**Console:**

1. Go to **Buckets** → **Create Bucket**.
2. **Bucket Name**: `ams-assets` (must match `AWS_STORAGE_BUCKET_NAME` exactly).
3. Leave **Versioning**, **Object Locking**, and **Quota** at their defaults unless you have a specific retention requirement.
4. Click **Create Bucket**.

**CLI** (run inside the running `minio` container using an ad-hoc `mc` alias, since the `minio-init` alias does not persist):

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc mb ams_minio/ams-assets &&
  mc ls ams_minio
"
```

Verify:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc ls ams_minio/ams-assets
"
```

An empty listing (no error) confirms the bucket exists.

> If you use `MinIOStorageBackend` directly (Step 6) with `auto_create_bucket: True` in its config, `_ensure_bucket_exists()` (`apps/core/storage/minio_backend.py:40-48`) will create the bucket for you the first time that backend is instantiated — but only once that code path is actually reachable (it currently is not; see [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you)).

---

## Step 4 — Rotate the Root Password

The compose file ships with a placeholder root password that **must** be changed before any real deployment.

1. Edit `docker-compose.onprem.yml:49`:
   ```yaml
   MINIO_ROOT_PASSWORD: <your-strong-password>
   ```
2. Also update the matching value in the `x-backend-infra-env` anchor at line 80 (`AWS_SECRET_ACCESS_KEY`) **only if** the backend is still authenticating as the root user — once you create a scoped access key (Step 5) this becomes unnecessary, since the backend should no longer use the root credentials at all.
3. Recreate the affected containers (env vars are baked in at container start):
   ```bash
   docker compose -f docker-compose.onprem.yml up -d minio minio-init backend worker
   ```

> Changing `MINIO_ROOT_PASSWORD` after the container has already written data does **not** lock you out — MinIO reads root credentials from the environment on every start, it does not persist them into `/data`. However, any previously-issued access keys / service accounts remain valid and unaffected — root password rotation and service-account rotation are independent.

---

## Step 5 — Key Generation (Access Keys / Service Accounts)

**Never leave the backend authenticating as the MinIO root user in a real deployment.** Today's `docker-compose.onprem.yml` does exactly that (`AWS_ACCESS_KEY_ID: ams_minio`, the root user) — treat this as a bootstrap default to replace, not a target state.

### Option A — Access Key from the Console (simplest)

1. Log in to the Console as the root user (Step 2).
2. Go to **Access Keys** → **Create access key**.
3. Leave **Restrict beyond user policy** unchecked for a first pass (it inherits the creating user's policy — i.e. full root access) or attach a scoped policy from Step 7 for least privilege.
4. Click **Create**. The Secret Key is shown **once** — copy it immediately.
5. Update `docker-compose.onprem.yml:79-80`:
   ```yaml
   AWS_ACCESS_KEY_ID: <generated access key>
   AWS_SECRET_ACCESS_KEY: <generated secret key>
   ```
6. Restart the app services:
   ```bash
   docker compose -f docker-compose.onprem.yml restart backend worker scheduler
   ```

### Option B — Scoped IAM User + Access Key via `mc` (recommended, least privilege)

This is the mechanism [AMS Setup](#ams-setup) (top of this document) uses to create the `ams-backend` user and attach `ams-policy` — a policy scoped to any bucket prefixed `ams`, instead of an access key tied to the root account. See that section for the exact policy JSON and full walkthrough; reproduced here in short form:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user add ams_minio ams-backend '<a-strong-password>' &&
  mc admin policy attach ams_minio ams-policy --user ams-backend &&
  mc admin user info ams_minio ams-backend
"
```

(`ams-policy` must already exist — see [AMS Setup](#ams-setup) to create it before attaching.)

For programmatic access, generate a service-account access key/secret pair scoped to that user rather than using the user's own console password:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user svcacct add ams_minio ams-backend --name ams-backend-svc
"
```

This prints an `Access Key` / `Secret Key` pair scoped to the `ams-backend` user's policy — put those, not the root credentials, into `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`.

### Key rotation

Service-account keys can be rotated without deleting the underlying IAM user (no application downtime beyond the container restart to pick up new env values):

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin user svcacct add ams_minio ams-backend --name ams-backend-svc-v2 &&
  mc admin user svcacct disable ams_minio <old-access-key> &&
  mc admin user svcacct rm ams_minio <old-access-key>
"
```

Update `docker-compose.onprem.yml` with the new key pair and restart `backend worker scheduler` after every rotation, same as any other credential change in this stack.

---

## Step 6 — Backend Integration (current state)

The AMS backend has **two, mostly-disconnected** storage-configuration layers. Understanding both prevents confusion when `USE_S3=true` doesn't appear to do anything.

### Layer 1 — Django `DEFAULT_FILE_STORAGE` (global, `django-storages`)

- `backend/settings/base.py:281` hardcodes:
  ```python
  DEFAULT_FILE_STORAGE = "storages.backends.azure_storage.AzureStorage"
  ```
  with no branch on `INFRA_PROVIDER`.
- `backend/settings/production.py:131-145` is the **only** place that conditionally overrides this, gated on `USE_S3`:
  ```python
  if os.environ.get('USE_S3', 'False').lower() == 'true':
      AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
      AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
      AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
      AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME', 'us-east-1')
      AWS_DEFAULT_ACL = 'private'
      AWS_S3_CUSTOM_DOMAIN = None
      STATICFILES_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
      DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
  ```
  Note this block **never sets `AWS_S3_ENDPOINT_URL`** — even here, `S3Boto3Storage` would default to talking to real AWS S3, not MinIO, unless you add that line.
- `backend/settings/development.py` only does `from .base import *` — it **never reads `USE_S3` or any `AWS_S3_*` variable at all.**
- `docker-compose.onprem.yml` builds `backend`/`worker`/`scheduler` from `backend/Dockerfile.local`, which hardcodes `ENV DJANGO_SETTINGS_MODULE=settings.development`. **Result: the `USE_S3`/`AWS_S3_*` env vars injected by the compose file currently have no effect on Django's file storage** — uploads still go through the Azure backend configured in `base.py`, regardless of `INFRA_PROVIDER=onpremise`.

To actually make Django's `DEFAULT_FILE_STORAGE` use MinIO for the on-prem stack, you have two options:
1. Add the same `USE_S3` branch (plus `AWS_S3_ENDPOINT_URL = os.environ.get('AWS_S3_ENDPOINT_URL')` and `AWS_S3_USE_SSL = False`) to `settings/development.py`, **or**
2. Point the on-prem compose build at `backend/Dockerfile` (which sets `DJANGO_SETTINGS_MODULE=settings.production`) instead of `Dockerfile.local`.

Either change is a code change, not a config/doc change — flag it to your team before assuming media uploads are hitting MinIO today.

### Layer 2 — `StorageManager` (per-tenant, app-level)

Separately from Django's global storage setting, `apps/core/storage/` implements a **per-tenant** storage router used directly by application code (`apps/documents`, `apps/assets`, `apps/floor_plans`, `apps/bulk_uploads`, etc. — 27 call sites reference `get_storage_manager`/`StorageManager`):

```python
# apps/core/storage/manager.py:31-37
BACKENDS = {
    # 's3': S3StorageBackend,               # Before uncommenting, ensure S3Backend is implemented and Tested
    'azure': AzureBlobStorageBackend,
    # 'minio': MinIOStorageBackend,         # Before uncommenting, ensure MinIOBackend is implemented and Tested
    # 'ftp': FTPStorageBackend,             # Before uncommenting, ensure FTPBackend is implemented and Tested
    # 'sftp': SFTPStorageBackend,           # Before uncommenting, ensure SFTPBackend is implemented and Tested
}
```

`MinIOStorageBackend` (`apps/core/storage/minio_backend.py`) is fully implemented — `save`, `open`, `delete`, `exists`, `size`, `get_metadata`, `list_files`, `copy`, `move`, presigned URLs, public/private bucket policy toggling — but is **commented out of the active registry**, so `StorageManager` can never select it today.

This layer is also **per-tenant, not global**: `StorageManager._get_tenant_storage_config()` (`manager.py:49-68`) looks up `ClientOrganization.connection_configuration.storage_key_vault_uri`, fetches a JSON blob from Vault via `ConnectionService.get_storage_connection_string()` (`apps/multi_tenancy/service.py:903-923`), and expects a shape like:

```json
{
  "azure": { "primary": true, "...": "..." }
}
```

To wire a tenant to MinIO once the backend is uncommented, that tenant's Vault-stored config would need a `"minio"` key instead:

```json
{
  "minio": {
    "primary": true,
    "endpoint": "minio:9000",
    "access_key": "<scoped access key from Step 5>",
    "secret_key": "<scoped secret key from Step 5>",
    "bucket_name": "ams-assets",
    "secure": false,
    "auto_create_bucket": true
  }
}
```

`secure: false` is required — the compose stack serves MinIO over plain HTTP, but `Minio(...)` defaults to `secure=True` (`minio_backend.py:30`), which would fail to connect against this stack unless explicitly overridden.

This tenant-config layer is entirely independent of the `AWS_*`/`USE_S3` env vars from Layer 1 — enabling one does not enable the other.

---

## Step 7 — Policies: Creation and Functionality

MinIO has two distinct kinds of "policy" — keep them separate:

### IAM policies (who can do what)

Attached to a user/service account, scoping their API permissions to specific buckets/actions — this is what least-privilege backend access (Step 5, Option B) depends on. AMS's actual policy — `ams-policy`, full bucket admin + full object access scoped to any `ams*`-prefixed bucket — is defined in full in [AMS Setup](#ams-setup) at the top of this document; the commands there create the policy file, register it with `mc admin policy create`, and attach it with `mc admin policy attach ams_minio ams-policy --user ams-backend`.

The general shape of any such policy is the same regardless of scope: a `Statement` list of `{Effect, Action, Resource}` blocks, where `Resource` is an S3 ARN — `arn:aws:s3:::<bucket>` for bucket-level actions like `ListBucket`/`CreateBucket`, and `arn:aws:s3:::<bucket>/*` for object-level actions like `GetObject`/`PutObject`/`DeleteObject`. Narrowing `Resource` to a specific bucket (or, as `ams-policy` does, a bucket-name prefix) is what makes a compromised key low-blast-radius — it cannot touch buckets or objects outside that scope, cannot create/delete unrelated buckets, and cannot manage other IAM users.

### Bucket policies (anonymous/public access)

Separate from IAM, a **bucket policy** controls what *unauthenticated* requests can do against a bucket — this is what `MinIOStorageBackend.make_public()` / `make_private()` toggle (`apps/core/storage/minio_backend.py:288-332`):

```python
# make_public() — apps/core/storage/minio_backend.py:296-311
policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"AWS": "*"},
            "Action": ["s3:GetObject"],
            "Resource": [f"arn:aws:s3:::{self.bucket_name}/*"]
        }
    ]
}
self.client.set_bucket_policy(self.bucket_name, json.dumps(policy))
```

`make_private()` simply calls `delete_bucket_policy()`, removing anonymous access entirely (falls back to requiring IAM credentials for every request).

For AMS's use case (asset documents, images, floor plans — nearly all tenant-scoped, sensitive business data), **keep `ams-assets` private** and serve files via presigned URLs (`get_signed_url` / `get_download_signed_url` / `get_inline_signed_url` in the same file) rather than making the bucket public. Only use `make_public()` for genuinely public assets (e.g. branding images shown pre-login), and even then prefer a dedicated public bucket rather than toggling the policy on `ams-assets`.

You can inspect the current bucket policy at any time:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc anonymous get ams_minio/ams-assets
"
```

`Access permission for ` `ams_minio/ams-assets` `is 'none'` confirms the bucket is private (the correct default state).

---

## Step 8 — Identity Management Summary

| Identity | Type | Scope | Where created |
|----------|------|-------|----------------|
| `ams_minio` (root) | Root superuser | Full cluster admin — bucket create/delete, IAM management, all data | `MINIO_ROOT_USER`/`MINIO_ROOT_PASSWORD` in `docker-compose.onprem.yml` |
| `ams-backend` (recommended) | IAM user | Scoped to any `ams*`-prefixed bucket via `ams-policy` | [AMS Setup](#ams-setup) |
| `ams-backend-svc` (recommended) | Service account / access key | Inherits `ams-backend`'s policy; used for the actual key pair in env vars | [AMS Setup](#ams-setup) |

**Rules of thumb:**
- The root user should never be used for day-to-day application traffic — treat it like the Vault root token: break-glass only, used to bootstrap IAM users/policies, then set aside.
- One service account per consuming application/environment makes rotation and revocation independent — if the backend's key leaks, disable/remove only that service account without affecting other integrations.
- There is no MinIO-side session/token expiry mechanism analogous to Vault's periodic tokens — access keys are valid until explicitly disabled or removed. Rotate on a schedule (Step 5) rather than relying on expiry.
- MinIO also supports OpenID Connect federation (`mc admin idp openid add`) so users could authenticate to the Console via Authentik instead of local MinIO accounts. This is **not configured** in this stack (the on-prem Kubernetes/Helm proof-of-concept under `Infrastructure/onprem-poc/` notes it as a future TODO) — Console access today is local-account-only (the root user, or any `mc admin user add` accounts you create).

---

## Step 9 — Monitoring and Logs

MinIO has no monitoring/observability wiring in this repo today — this section documents what MinIO exposes natively so you can wire it in if needed; none of it is deployed automatically.

### Container logs

```bash
docker logs minio_ams_instance
docker logs -f minio_ams_instance          # follow
docker logs minio_init_ams_instance        # one-shot init output
```

MinIO logs API requests, startup/shutdown events, and errors to stdout/stderr by default (Docker's default `json-file` log driver — no custom driver is configured for either `minio` or `minio-init` in the compose file).

### Health endpoint

Used by the container's own healthcheck; you can also poll it manually:

```bash
docker exec minio_ams_instance curl -f http://localhost:9000/minio/health/ready   # readiness
docker exec minio_ams_instance curl -f http://localhost:9000/minio/health/live    # liveness
```

### Prometheus metrics (available, not wired)

MinIO exposes a native Prometheus-compatible metrics endpoint (no sidecar needed):

```
http://minio:9000/minio/v2/metrics/cluster
http://minio:9000/minio/v2/metrics/bucket
```

Authenticated scraping requires a bearer token generated via:

```bash
docker run --rm --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin prometheus generate ams_minio
"
```

This prints a ready-to-paste Prometheus scrape-config block (`job_name`, `bearer_token`, `metrics_path`). No `prometheus.yml` in this repo currently references MinIO — the only Prometheus configs live under `Infrastructure/IaC/kubernetes/observability/`, and the on-prem Docker Compose stack has no Prometheus/Grafana service at all. Adding MinIO metrics collection is future work.

### Admin trace / audit log (ad hoc debugging)

For live request tracing during troubleshooting (not persisted, terminal-only):

```bash
docker run --rm -it --network ams_onprem_network minio/mc:latest sh -c "
  mc alias set ams_minio http://minio:9000 ams_minio changeme_minio_password &&
  mc admin trace ams_minio
"
```

Press Ctrl+C to stop. Add `-v` for verbose (headers + body) tracing.

---

## Known Gaps — What This Compose File Does Not Do For You

Recap of everything flagged inline above, in one place, so this is easy to hand to whoever picks up the integration work next:

1. **No bucket auto-creation.** `minio-init` only runs `mc alias set`; `ams-assets` must be created manually (Step 3) or via `auto_create_bucket: True` once `MinIOStorageBackend` is reachable.
2. **No scoped credentials by default.** The backend is configured with the MinIO **root** access key/secret out of the box (`docker-compose.onprem.yml:79-80`). Replace with the `ams-backend` scoped service account (see [AMS Setup](#ams-setup)) before any real deployment.
3. **`USE_S3`/`AWS_S3_*` env vars currently have no effect** on Django's global `DEFAULT_FILE_STORAGE`, because the on-prem stack runs `settings.development` (via `Dockerfile.local`), which never reads them — only `settings.production` does, and even there `AWS_S3_ENDPOINT_URL` is never applied. Media uploads still flow through the hardcoded Azure backend in `settings/base.py:281` regardless of `INFRA_PROVIDER`.
4. **`MinIOStorageBackend` is commented out** of `StorageManager.BACKENDS` (`apps/core/storage/manager.py:31-37`) pending sign-off on the per-tenant wiring described in Step 6, Layer 2 — the per-tenant storage router cannot select MinIO today even if a tenant's Vault config asked for it. The class itself is instantiable and its methods are verified working end-to-end by `check_minio` (see [AMS Setup](#5-verify-with-the-diagnostic-command)) — what's left is exclusively the tenant-config wiring, not the backend implementation.
5. **No IAM/bucket bootstrap automation.** Everything in Steps 3, 5, and 7 (bucket creation, service accounts, policies) is manual and must be repeated if the `minio_data` volume is ever recreated from scratch.
6. **No monitoring wired up.** Prometheus metrics are available natively (Step 9) but nothing in this repo scrapes them.
7. **Two separate on-prem tracks exist in this repo** — this Docker Compose stack (Authentik + Vault + this MinIO setup) and a separate Kubernetes/Helm proof-of-concept under `Infrastructure/onprem-poc/` that also deploys MinIO (via the `minio/minio` Helm chart) alongside Harbor (Keycloak has been removed from the POC; Authentik is the project IDP), with different bucket names (`ams-uploads`, `ams-exports`, `harbor-backups`). Don't conflate the two — this document covers only the `docker-compose.onprem.yml` stack.

---

## Verification Checklist

- [ ] **Container healthy**: `docker ps --filter name=minio_ams_instance` shows `(healthy)`
- [ ] **Init ran**: `docker logs minio_init_ams_instance` shows `MinIO alias configured`
- [ ] **Console reachable**: `http://<host>:9001` loads and accepts root credentials
- [ ] **Bucket exists**: `mc ls ams_minio/ams-assets` returns without error
- [ ] **Automated diagnostic passes**: `docker exec backend_ams_instance python manage.py check_minio` ends with `PASSED N / N checks` — this alone covers most of the checklist items below in one command
- [ ] **Root password rotated**: `MINIO_ROOT_PASSWORD` in `docker-compose.onprem.yml` is no longer `changeme_minio_password`
- [ ] **Scoped credentials in use**: `AWS_ACCESS_KEY_ID` in the `x-backend-infra-env` anchor is the `ams-backend-svc` access key, not the root user (`ams_minio`)
- [ ] **`ams-policy` attached**: `mc admin user info ams_minio ams-backend` shows `PolicyName: ams-policy`
- [ ] **Bucket policy correct**: `mc anonymous get ams_minio/ams-assets` reports `none` (private) unless you have deliberately made it public
- [ ] **Backend wiring confirmed** (only if you've done the Step 6 code changes): uploading a document/asset image through the app actually lands in `ams-assets` — verify with `mc ls ams_minio/ams-assets --recursive`

---

## Troubleshooting

### `mc alias set` fails with connection refused

`minio` is not yet healthy. Check `docker ps` and `docker logs minio_ams_instance` — a common cause is the `minio_data` volume having permission issues from a previous run; recreate the volume only if you're certain no data needs to be preserved.

### Backend gets `SignatureDoesNotMatch` or `InvalidAccessKeyId`

The `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` in `docker-compose.onprem.yml`'s `x-backend-infra-env` anchor don't match a valid MinIO identity. Re-check Step 5 — if you rotated or removed the key without updating the compose file, the backend is still using the stale value until restarted.

### Backend connects via HTTPS and fails to reach `minio:9000`

`AWS_S3_ENDPOINT_URL` is `http://minio:9000` (no TLS). If your storage client defaults to `secure=True` (as `MinIOStorageBackend` does — `minio_backend.py:30`) or `django-storages`' `AWS_S3_USE_SSL` defaults true, the connection will fail or hang. Explicitly set `secure: false` / `AWS_S3_USE_SSL = False` for this stack.

### Uploads still appear to go to Azure even with `USE_S3=true`

Expected given the current wiring — see [Known Gaps](#known-gaps--what-this-compose-file-does-not-do-for-you) item 3. Confirm which settings module is active: `docker exec backend_ams_instance printenv DJANGO_SETTINGS_MODULE`. If it prints `settings.development`, the `USE_S3` branch in `settings/production.py` is never evaluated.

### `mc admin policy attach` fails with "policy does not exist"

Create the policy (Step 7) before attaching it — `mc admin policy create` and `mc admin policy attach` are separate steps; a typo in the policy name between the two commands is the most common cause.

### Console shows "Anonymous Access unavailable" or won't let you edit an object's metadata

Both are MinIO Console (not app) UI features backed by real S3 actions the itemized version of `ams-policy` didn't grant — `s3:PutBucketPolicy`/`s3:GetBucketPolicy` (already present) drive Anonymous Access, but Console's "Edit Metadata" flow also touches `s3:PutObjectTagging`/`s3:GetObjectTagging` (and, for locked buckets, `s3:PutObjectRetention`/`s3:PutObjectLegalHold`), which were missing from an itemized `AmsFullObjectAccess` action list. Fixed by widening that statement to the wildcarded `s3:GetObject*`/`s3:PutObject*`/`s3:DeleteObject*` forms shown in AMS Setup above — confirmed working end-to-end via `mc tag set`/`mc anonymous set` using the scoped `ams-backend-svc` credentials.

If you still see it greyed out immediately after updating the policy: **log out and back in** to the Console (or hard-refresh). The Console caches the signed-in user's effective permission set for the session; it does not always pick up a live `mc admin policy create` update to a policy already attached to the account you're currently browsing as.

### Console blocks almost every object action (Tags, Share, Legal Hold, Retention, Inspect...), not just Anonymous Access

This is two different problems that show up together and look identical (a generic "you require additional permissions" tooltip), so diagnose them separately — don't assume it's all one policy issue:

1. **Tags / Share / Download / Inspect / Display Object Versions greyed out** — almost always the same stale-session cache described above. Verify with `mc` using the exact same access key before touching the policy again:
   ```bash
   mc tag set ams_scoped/<bucket>/<object> 'k=v'
   mc share download ams_scoped/<bucket>/<object>
   mc stat ams_scoped/<bucket>/<object>
   ```
   If these succeed but the Console still blocks the equivalent buttons, it's the session cache — log all the way out and back in.

2. **Legal Hold / Retention greyed out even after re-login** — check whether the *bucket* has Object Lock enabled at all:
   ```bash
   mc legalhold info ams_scoped/<bucket>/<object>
   mc retention info ams_scoped/<bucket>/<object>
   ```
   If either returns `Bucket lock needs to be enabled in order to use this feature` or `does not support locking`, this is not a policy problem — Object Lock can only be turned on **at bucket-creation time** (`make_bucket(..., object_lock=True)` / `mc mb --with-lock`), never added to an existing bucket. `ams-policy` already grants `PutObjectRetention`/`PutObjectLegalHold` (verified by `check_minio`'s Object Lock section against a dedicated lock-enabled test bucket) — a bucket created without the lock flag will never expose these Console features no matter what the policy says. Enabling it on an existing bucket like `ams-assets` means creating a new lock-enabled bucket and migrating the data over — a deliberate, disruptive change, not a policy fix.

### Presigned download URLs point at `minio:9000` and fail in the browser

Symptom: a document/bulk-upload download link returned by the API looks like `http://minio:9000/ams-<tenant>/...&X-Amz-Signature=...` and the browser can't load it — `minio` is the Docker-internal service DNS name, only resolvable *inside* the compose network, never from a host browser.

Root cause: `MinIOStorageBackend` signs presigned URLs against a separate `public_endpoint` config value specifically so the signed host can differ from the internal one used for server-to-server calls (`apps/core/storage/minio_backend.py`, see the `public_client` split in `__init__`). A tenant provisioned before this field existed has no `public_endpoint` key in its Vault-stored MinIO config, so it falls back to signing against the internal `endpoint` (`minio:9000`) for both internal and public use.

Fix — patch the affected tenant's stored config directly (its `ConnectionConfiguration.storage_key_vault_uri` Vault secret) to add the missing key, matching this stack's `AWS_S3_PUBLIC_ENDPOINT_URL` (`http://localhost:9000`):

```python
# docker exec -i backend_ams_instance python manage.py shell
from django.conf import settings
from apps.multi_tenancy.models import ClientOrganization, ConnectionConfiguration, InfraProvider
from apps.multi_tenancy.service import ConnectionService
from apps.core.infrastructure.utils import get_vault
from apps.core.infrastructure.registry import initialize as init_infra_registry

init_infra_registry()  # manage.py shell skips CoreConfig.ready()'s normal infra init

o = ClientOrganization.objects.get(slug="<tenant-slug>")
cc = ConnectionConfiguration.objects.get(client_organization=o)
conns = ConnectionService.get_storage_connections(cc)
conns["minio"]["public_endpoint"] = settings.AWS_S3_PUBLIC_ENDPOINT_URL

secret_name = cc.storage_key_vault_uri.split("/data/")[1].split("?")[0]
get_vault().set_secret(secret_name, conns)
ConnectionService.invalidate_connection_string_cache(cc)

ip = InfraProvider.objects.get(client_organization=o)
ip.set_resource("storage", {"public_endpoint": settings.AWS_S3_PUBLIC_ENDPOINT_URL})
```

**Then restart the backend: `docker compose -f docker-compose.onprem.yml restart backend`.** This step is not optional — `ConnectionStringCache` (`apps/multi_tenancy/connection_cache.py`) is a two-tier cache (an in-process dict, checked first, backed by Redis for cross-process sharing). Running the script above in a one-off `manage.py shell` process correctly invalidates Redis, but the *live* backend server process already has the old config cached in its own in-memory dict (up to 1 hour TTL) and never re-checks Redis once warm — so without a restart, requests keep getting the stale `minio:9000` URL for up to an hour despite the fix being "applied."

This is Vault/Postgres state, not code — it doesn't show up in `git diff` or `git log`, and will need to be reapplied if the tenant's Vault secret is ever recreated from scratch (e.g. a wiped `vault_data` volume) rather than carried over from a backup.
