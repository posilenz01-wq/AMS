import io
import json
import uuid
from datetime import datetime, timedelta

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from minio import Minio
from minio.commonconfig import ENABLED, CopySource, Filter
from minio.deleteobjects import DeleteObject
from minio.error import S3Error
from minio.lifecycleconfig import Expiration, LifecycleConfig, Rule as LifecycleRule
from minio.objectlockconfig import DAYS, GOVERNANCE, ObjectLockConfig
from minio.retention import Retention
from minio.sseconfig import Rule as SSERule, SSEConfig
from minio.tagging import Tags
from minio.versioningconfig import SUSPENDED, VersioningConfig
from minio.notificationconfig import NotificationConfig


DIVIDER = "═" * 52

ROOT_USERNAME_HINT = "ams_minio"


class Command(BaseCommand):
    help = (
        "Diagnose MinIO connectivity and exercise the entire ams-policy "
        "surface: env check, connectivity, bucket lifecycle, bucket policy "
        "and versioning management, extended bucket config (tagging, "
        "lifecycle, encryption, notification), object CRUD and tagging, "
        "presigned URLs, public/private bucket-policy behaviour, object "
        "lock/retention/legal-hold/governance-bypass, least-privilege scope "
        "enforcement, and the MinIOStorageBackend application wrapper."
    )

    # ------------------------------------------------------------------
    # CLI arguments
    # ------------------------------------------------------------------

    def add_arguments(self, parser):
        parser.add_argument(
            "--endpoint",
            default=settings.AWS_S3_ENDPOINT_URL,
            help="MinIO API endpoint, e.g. http://minio:9000 (default: settings.AWS_S3_ENDPOINT_URL)",
        )
        parser.add_argument(
            "--access-key",
            default=settings.AWS_ACCESS_KEY_ID,
            help="Access key (default: settings.AWS_ACCESS_KEY_ID)",
        )
        parser.add_argument(
            "--secret-key",
            default=settings.AWS_SECRET_ACCESS_KEY,
            help="Secret key (default: settings.AWS_SECRET_ACCESS_KEY; never echoed to output)",
        )
        parser.add_argument(
            "--bucket",
            default=settings.AWS_STORAGE_BUCKET_NAME,
            help="Configured application bucket to check for existence "
            "(default: settings.AWS_STORAGE_BUCKET_NAME)",
        )
        parser.add_argument(
            "--test-prefix",
            default="ams-check",
            help="Prefix for the ephemeral test bucket(s) — must start with "
            "'ams' to fall inside ams-policy's Resource scoping "
            "(default: ams-check)",
        )
        parser.add_argument(
            "--skip-negative-test",
            action="store_true",
            help="Skip the least-privilege scope boundary test",
        )
        parser.add_argument(
            "--skip-cleanup",
            action="store_true",
            help="Keep the ephemeral test bucket/objects after the run",
        )

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def handle(self, *args, **options):
        endpoint = options["endpoint"].strip()
        access_key = options["access_key"].strip()
        secret_key = options["secret_key"]
        bucket = options["bucket"].strip()
        test_prefix = options["test_prefix"].strip("/")
        skip_negative_test = options["skip_negative_test"]
        skip_cleanup = options["skip_cleanup"]

        passed = 0
        failed = 0
        total_sections = 14

        def ok(label, detail=""):
            nonlocal passed
            passed += 1
            msg = f"  ✓ {label}"
            if detail:
                msg += f"  {detail}"
            self.stdout.write(self.style.SUCCESS(msg))

        def fail(label, detail=""):
            nonlocal failed
            failed += 1
            msg = f"  ✗ {label}"
            if detail:
                msg += f"  {detail}"
            self.stdout.write(self.style.ERROR(msg))

        def warn(label, detail=""):
            msg = f"  ! {label}"
            if detail:
                msg += f"  {detail}"
            self.stdout.write(self.style.WARNING(msg))

        def section(n, title):
            self.stdout.write(f"\n[{n}/{total_sections}] {title}")

        # ── Header ────────────────────────────────────────────────────
        self.stdout.write(DIVIDER)
        self.stdout.write("  MinIO Diagnostic — check_minio")
        self.stdout.write(DIVIDER)

        # ==============================================================
        # 1. Environment Variables
        # ==============================================================
        section(1, "Environment Variables")

        if endpoint:
            ok("AWS_S3_ENDPOINT_URL", endpoint)
        else:
            fail("AWS_S3_ENDPOINT_URL", "(not set — pass --endpoint or set AWS_S3_ENDPOINT_URL)")

        if access_key:
            ok("AWS_ACCESS_KEY_ID", access_key)
        else:
            fail("AWS_ACCESS_KEY_ID", "(not set — pass --access-key or set AWS_ACCESS_KEY_ID)")

        if secret_key:
            ok("AWS_SECRET_ACCESS_KEY", "(set)")
        else:
            fail("AWS_SECRET_ACCESS_KEY", "(not set — pass --secret-key or set AWS_SECRET_ACCESS_KEY)")

        if bucket:
            ok("AWS_STORAGE_BUCKET_NAME", bucket)
        else:
            fail("AWS_STORAGE_BUCKET_NAME", "(not set — pass --bucket or set AWS_STORAGE_BUCKET_NAME)")

        is_root_identity = access_key == ROOT_USERNAME_HINT
        if is_root_identity:
            warn(
                "Identity",
                f"AWS_ACCESS_KEY_ID is {ROOT_USERNAME_HINT!r} — this is the documented "
                "MinIO root username for this deployment. Replace with the scoped "
                "'ams-backend-svc' access key per the AMS Setup section of "
                "minio_initial_setup.md before any real deployment.",
            )
        else:
            ok("Identity", f"{access_key!r} (not the documented root username)")

        if not (endpoint and access_key and secret_key and bucket):
            self._print_summary(passed, failed)
            raise CommandError("Aborting: required configuration is missing — see failures above.")

        # ==============================================================
        # 2. Client Initialization & Connectivity
        # ==============================================================
        section(2, "Client Initialization & Connectivity")

        host, secure = self._parse_endpoint(endpoint)

        try:
            client = Minio(host, access_key=access_key, secret_key=secret_key, secure=secure)
            ok("Minio client constructed", f"host={host}  secure={secure}")
        except Exception as exc:
            fail("Minio client constructed", str(exc))
            self._print_summary(passed, failed)
            raise CommandError("Aborting: cannot construct the MinIO client.")

        try:
            buckets = client.list_buckets()
            ok("list_buckets()", f"{len(buckets)} bucket(s) visible")
        except Exception as exc:
            fail("list_buckets()", str(exc))
            self._print_summary(passed, failed)
            raise CommandError(
                "Aborting: cannot reach MinIO — check --endpoint/--access-key/--secret-key."
            )

        # ==============================================================
        # 3. Configured Bucket Existence
        # ==============================================================
        section(3, "Configured Bucket Existence")

        try:
            if client.bucket_exists(bucket):
                ok(f"bucket_exists('{bucket}')", "True")
            else:
                fail(
                    f"bucket_exists('{bucket}')",
                    f"not found — create it with: mc mb ams_minio/{bucket}  "
                    "(see minio_initial_setup.md Step 3)",
                )
        except Exception as exc:
            fail(f"bucket_exists('{bucket}')", str(exc))

        # ==============================================================
        # 4. Ephemeral Test Bucket — Create
        # ==============================================================
        section(4, "Ephemeral Test Bucket — Create")

        suffix = uuid.uuid4().hex[:8]

        if not test_prefix.startswith("ams"):
            warn(
                "--test-prefix",
                f"{test_prefix!r} does not start with 'ams' — most of this "
                "diagnostic will fail against ams-policy's Resource scoping "
                "(arn:aws:s3:::ams*). Use the default 'ams-check' unless you "
                "intend to test a different policy.",
            )

        test_bucket = f"{test_prefix}-{suffix}"

        try:
            client.make_bucket(test_bucket)
            ok(f"make_bucket('{test_bucket}')", "created (s3:CreateBucket)")
        except Exception as exc:
            fail(f"make_bucket('{test_bucket}')", str(exc))
            self._print_summary(passed, failed)
            raise CommandError(
                "Aborting: cannot create the ephemeral test bucket — the rest of "
                "this diagnostic depends on it. Confirm the configured identity "
                "has s3:CreateBucket on an 'ams*' bucket name."
            )

        # ==============================================================
        # 5. Bucket Policy & Versioning Management
        # ==============================================================
        section(5, "Bucket Policy & Versioning Management")

        try:
            client.get_bucket_policy(test_bucket)
            fail("get_bucket_policy() before any policy set", "expected NoSuchBucketPolicy, got a policy")
        except S3Error as exc:
            if exc.code == "NoSuchBucketPolicy":
                ok("get_bucket_policy() before any policy set", "NoSuchBucketPolicy (private by default)")
            else:
                fail("get_bucket_policy() before any policy set", str(exc))
        except Exception as exc:
            fail("get_bucket_policy() before any policy set", str(exc))

        read_only_policy = json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{test_bucket}/*"],
                    }
                ],
            }
        )

        try:
            client.set_bucket_policy(test_bucket, read_only_policy)
            ok("set_bucket_policy()", "applied (s3:PutBucketPolicy)")
        except Exception as exc:
            fail("set_bucket_policy()", str(exc))

        try:
            policy_back = client.get_bucket_policy(test_bucket)
            if policy_back:
                ok("get_bucket_policy() after set", "policy present (s3:GetBucketPolicy)")
            else:
                fail("get_bucket_policy() after set", "empty response")
        except Exception as exc:
            fail("get_bucket_policy() after set", str(exc))

        try:
            client.delete_bucket_policy(test_bucket)
            ok("delete_bucket_policy()", "removed (s3:DeleteBucketPolicy)")
        except Exception as exc:
            fail("delete_bucket_policy()", str(exc))

        try:
            versioning = client.get_bucket_versioning(test_bucket)
            ok("get_bucket_versioning() before enabling", versioning.status_string)
        except Exception as exc:
            fail("get_bucket_versioning() before enabling", str(exc))

        try:
            client.set_bucket_versioning(test_bucket, VersioningConfig(ENABLED))
            ok("set_bucket_versioning(ENABLED)", "applied (s3:PutBucketVersioning)")
        except Exception as exc:
            fail("set_bucket_versioning(ENABLED)", str(exc))

        try:
            versioning = client.get_bucket_versioning(test_bucket)
            if versioning.status == ENABLED:
                ok("get_bucket_versioning() after enabling", versioning.status_string)
            else:
                fail("get_bucket_versioning() after enabling", f"expected Enabled, got {versioning.status_string}")
        except Exception as exc:
            fail("get_bucket_versioning() after enabling", str(exc))

        try:
            # Suspend again so objects created below get a "null" version and
            # plain remove_object() calls are real deletes, not delete markers
            # — otherwise cleanup's remove_bucket() would fail as non-empty.
            client.set_bucket_versioning(test_bucket, VersioningConfig(SUSPENDED))
            ok("set_bucket_versioning(SUSPENDED)", "restored so later deletes are real deletes")
        except Exception as exc:
            fail("set_bucket_versioning(SUSPENDED)", str(exc))

        # ==============================================================
        # 6. Extended Bucket Configuration — Tagging, Lifecycle,
        #    Encryption, Notification
        # ==============================================================
        section(6, "Extended Bucket Configuration — Tagging, Lifecycle, Encryption, Notification")

        try:
            bucket_tags = Tags.new_bucket_tags()
            bucket_tags["check-minio"] = suffix
            client.set_bucket_tags(test_bucket, bucket_tags)
            ok("set_bucket_tags()", "applied (s3:PutBucketTagging)")
        except Exception as exc:
            fail("set_bucket_tags()", str(exc))

        try:
            bucket_tags_back = client.get_bucket_tags(test_bucket)
            if bucket_tags_back and bucket_tags_back.get("check-minio") == suffix:
                ok("get_bucket_tags()", "value matches (s3:GetBucketTagging)")
            else:
                fail("get_bucket_tags()", f"expected check-minio={suffix!r}, got {bucket_tags_back}")
        except Exception as exc:
            fail("get_bucket_tags()", str(exc))

        try:
            client.delete_bucket_tags(test_bucket)
            ok("delete_bucket_tags()", "removed")
        except Exception as exc:
            fail("delete_bucket_tags()", str(exc))

        try:
            lifecycle_config = LifecycleConfig(
                [
                    LifecycleRule(
                        ENABLED,
                        rule_id="check-minio-expire",
                        rule_filter=Filter(prefix=""),
                        expiration=Expiration(days=1),
                    )
                ]
            )
            client.set_bucket_lifecycle(test_bucket, lifecycle_config)
            ok("set_bucket_lifecycle()", "applied (s3:PutLifecycleConfiguration)")
        except Exception as exc:
            fail("set_bucket_lifecycle()", str(exc))

        try:
            lifecycle_back = client.get_bucket_lifecycle(test_bucket)
            if lifecycle_back and lifecycle_back.rules:
                ok("get_bucket_lifecycle()", f"{len(lifecycle_back.rules)} rule(s) (s3:GetLifecycleConfiguration)")
            else:
                fail("get_bucket_lifecycle()", "no rules returned")
        except Exception as exc:
            fail("get_bucket_lifecycle()", str(exc))

        try:
            client.delete_bucket_lifecycle(test_bucket)
            ok("delete_bucket_lifecycle()", "removed")
        except Exception as exc:
            fail("delete_bucket_lifecycle()", str(exc))

        encryption_applied = False
        try:
            client.set_bucket_encryption(test_bucket, SSEConfig(SSERule.new_sse_s3_rule()))
            ok("set_bucket_encryption()", "applied (s3:PutEncryptionConfiguration)")
            encryption_applied = True
        except S3Error as exc:
            if exc.code == "NotImplemented":
                # Authorization succeeded (MinIO would return AccessDenied
                # first if ams-policy didn't grant PutEncryptionConfiguration)
                # — this specific failure means the cluster has no KMS
                # backend configured, which is an infra limitation of this
                # single-node on-prem stack, not a permissions gap.
                warn(
                    "set_bucket_encryption()",
                    "IAM permission confirmed (request was authorized), but "
                    "this MinIO instance has no KMS backend configured so SSE "
                    "cannot actually be enabled — not a policy gap",
                )
            else:
                fail("set_bucket_encryption()", str(exc))
        except Exception as exc:
            fail("set_bucket_encryption()", str(exc))

        if encryption_applied:
            try:
                encryption_back = client.get_bucket_encryption(test_bucket)
                if encryption_back:
                    ok("get_bucket_encryption()", "config present (s3:GetEncryptionConfiguration)")
                else:
                    fail("get_bucket_encryption()", "no config returned")
            except Exception as exc:
                fail("get_bucket_encryption()", str(exc))

            try:
                client.delete_bucket_encryption(test_bucket)
                ok("delete_bucket_encryption()", "removed")
            except Exception as exc:
                fail("delete_bucket_encryption()", str(exc))
        else:
            warn("get_bucket_encryption()/delete_bucket_encryption()", "skipped — no encryption was ever applied")

        try:
            client.set_bucket_notification(test_bucket, NotificationConfig())
            ok("set_bucket_notification()", "applied empty config (s3:PutBucketNotification)")
        except Exception as exc:
            fail("set_bucket_notification()", str(exc))

        try:
            client.get_bucket_notification(test_bucket)
            ok("get_bucket_notification()", "retrieved (s3:GetBucketNotification)")
        except Exception as exc:
            fail("get_bucket_notification()", str(exc))

        # ==============================================================
        # 7. Bucket & Object Listing
        # ==============================================================
        section(7, "Bucket & Object Listing")

        try:
            names = [b.name for b in client.list_buckets()]
            if test_bucket in names:
                ok("list_buckets()", f"'{test_bucket}' present among {len(names)} bucket(s) (s3:ListAllMyBuckets)")
            else:
                fail("list_buckets()", f"'{test_bucket}' missing from {names}")
        except Exception as exc:
            fail("list_buckets()", str(exc))

        try:
            objects = list(client.list_objects(test_bucket, recursive=True))
            if not objects:
                ok("list_objects() on empty bucket", "0 objects (s3:ListBucket)")
            else:
                warn(
                    "list_objects() on empty bucket",
                    f"expected 0, found {len(objects)} (stale objects from a prior run?)",
                )
        except Exception as exc:
            fail("list_objects() on empty bucket", str(exc))

        try:
            list(client.list_objects(test_bucket, recursive=True, include_version=True))
            ok("list_objects(include_version=True)", "succeeded (s3:ListBucketVersions)")
        except Exception as exc:
            fail("list_objects(include_version=True)", str(exc))

        # ==============================================================
        # 8. Object Operations
        # ==============================================================
        section(8, "Object Operations")

        payload = f"check-minio diagnostic payload {suffix}".encode()
        key1 = "diagnostic/object-1.txt"
        key2 = "diagnostic/object-1-copy.txt"

        try:
            client.put_object(test_bucket, key1, io.BytesIO(payload), length=len(payload))
            ok(f"put_object('{key1}')", f"{len(payload)} bytes (s3:PutObject)")
        except Exception as exc:
            fail(f"put_object('{key1}')", str(exc))

        try:
            stat = client.stat_object(test_bucket, key1)
            if stat.size == len(payload):
                ok(f"stat_object('{key1}')", f"size={stat.size} matches")
            else:
                fail(f"stat_object('{key1}')", f"size mismatch: expected {len(payload)}, got {stat.size}")
        except Exception as exc:
            fail(f"stat_object('{key1}')", str(exc))

        try:
            body = client.get_object(test_bucket, key1).read()
            if body == payload:
                ok(f"get_object('{key1}')", "content matches (s3:GetObject)")
            else:
                fail(f"get_object('{key1}')", "content mismatch")
        except Exception as exc:
            fail(f"get_object('{key1}')", str(exc))

        try:
            names = [o.object_name for o in client.list_objects(test_bucket, recursive=True)]
            if key1 in names:
                ok("list_objects() finds uploaded key", key1)
            else:
                fail("list_objects() finds uploaded key", f"'{key1}' missing from {names}")
        except Exception as exc:
            fail("list_objects() finds uploaded key", str(exc))

        try:
            client.copy_object(test_bucket, key2, CopySource(test_bucket, key1))
            ok(f"copy_object('{key1}' -> '{key2}')", "copied")
        except Exception as exc:
            fail(f"copy_object('{key1}' -> '{key2}')", str(exc))

        # Object tagging — this is what MinIO Console's "Edit Metadata" UI
        # writes under the hood (s3:PutObjectTagging/s3:GetObjectTagging),
        # covered by ams-policy's wildcarded s3:PutObject*/s3:GetObject*.
        try:
            tags = Tags.new_object_tags()
            tags["check-minio"] = suffix
            client.set_object_tags(test_bucket, key1, tags)
            ok(f"set_object_tags('{key1}')", "applied (s3:PutObjectTagging)")
        except Exception as exc:
            fail(f"set_object_tags('{key1}')", str(exc))

        try:
            tags_back = client.get_object_tags(test_bucket, key1)
            if tags_back and tags_back.get("check-minio") == suffix:
                ok(f"get_object_tags('{key1}')", "value matches (s3:GetObjectTagging)")
            else:
                fail(f"get_object_tags('{key1}')", f"expected check-minio={suffix!r}, got {tags_back}")
        except Exception as exc:
            fail(f"get_object_tags('{key1}')", str(exc))

        for key in (key1, key2):
            try:
                client.remove_object(test_bucket, key)
                ok(f"remove_object('{key}')", "deleted (s3:DeleteObject)")
            except Exception as exc:
                fail(f"remove_object('{key}')", str(exc))

        try:
            client.stat_object(test_bucket, key1)
            fail(f"stat_object('{key1}') after delete", "still exists")
        except S3Error as exc:
            if exc.code in ("NoSuchKey", "NoSuchObject"):
                ok(f"stat_object('{key1}') after delete", "confirmed gone")
            else:
                fail(f"stat_object('{key1}') after delete", str(exc))
        except Exception as exc:
            fail(f"stat_object('{key1}') after delete", str(exc))

        # ==============================================================
        # 9. Presigned URL Round-Trip
        # ==============================================================
        section(9, "Presigned URL Round-Trip")

        key3 = "diagnostic/presigned-get.txt"
        key4 = "diagnostic/presigned-put.txt"

        try:
            client.put_object(test_bucket, key3, io.BytesIO(payload), length=len(payload))

            get_url = client.presigned_get_object(test_bucket, key3, expires=timedelta(minutes=5))
            resp = requests.get(get_url, timeout=10)
            if resp.status_code == 200 and resp.content == payload:
                ok("presigned_get_object() round trip", "200 OK, content matches")
            else:
                fail(
                    "presigned_get_object() round trip",
                    f"status={resp.status_code}, content_matches={resp.content == payload}",
                )
        except Exception as exc:
            fail("presigned_get_object() round trip", str(exc))

        try:
            put_payload = f"check-minio presigned-put payload {suffix}".encode()
            put_url = client.presigned_put_object(test_bucket, key4, expires=timedelta(minutes=5))
            resp = requests.put(put_url, data=put_payload, timeout=10)
            if resp.status_code in (200, 204):
                stat = client.stat_object(test_bucket, key4)
                if stat.size == len(put_payload):
                    ok("presigned_put_object() round trip", f"HTTP {resp.status_code}, size matches")
                else:
                    fail("presigned_put_object() round trip", f"uploaded size {stat.size} != {len(put_payload)}")
            else:
                fail("presigned_put_object() round trip", f"HTTP {resp.status_code}")
        except Exception as exc:
            fail("presigned_put_object() round trip", str(exc))

        # ==============================================================
        # 10. Public/Private Bucket Policy — Functional Test
        # ==============================================================
        section(10, "Public/Private Bucket Policy — Functional Test")

        scheme = "https" if secure else "http"
        public_url = f"{scheme}://{host}/{test_bucket}/{key3}"

        try:
            client.set_bucket_policy(test_bucket, read_only_policy)
            resp = requests.get(public_url, timeout=10)
            if resp.status_code == 200:
                ok("Unauthenticated GET after make_public()-equivalent policy", "200 OK — public read works")
            else:
                fail("Unauthenticated GET after make_public()-equivalent policy", f"HTTP {resp.status_code}")
        except Exception as exc:
            fail("Unauthenticated GET after public policy", str(exc))

        try:
            client.delete_bucket_policy(test_bucket)
            resp = requests.get(public_url, timeout=10)
            if resp.status_code in (403, 404):
                ok(
                    "Unauthenticated GET after make_private()-equivalent policy",
                    f"HTTP {resp.status_code} — no longer public",
                )
            else:
                fail(
                    "Unauthenticated GET after make_private()-equivalent policy",
                    f"expected 403/404, got {resp.status_code}",
                )
        except Exception as exc:
            fail("Unauthenticated GET after private policy", str(exc))

        # ==============================================================
        # 11. Object Lock / Retention / Legal Hold / Governance Bypass
        # ==============================================================
        section(11, "Object Lock / Retention / Legal Hold / Governance Bypass")

        # Object lock can only be enabled at bucket-creation time, so this
        # needs its own dedicated bucket rather than reusing test_bucket.
        lock_bucket = f"{test_prefix}-lock-{suffix}"
        lock_key = "diagnostic/locked-object.txt"

        try:
            client.make_bucket(lock_bucket, object_lock=True)
            ok(f"make_bucket('{lock_bucket}', object_lock=True)", "created")
        except Exception as exc:
            fail(f"make_bucket('{lock_bucket}', object_lock=True)", str(exc))
            lock_bucket = None

        if lock_bucket is not None:
            try:
                lock_config = client.get_object_lock_config(lock_bucket)
                ok("get_object_lock_config()", f"mode={lock_config.mode} (s3:GetBucketObjectLockConfiguration)")
            except Exception as exc:
                fail("get_object_lock_config()", str(exc))

            try:
                client.set_object_lock_config(lock_bucket, ObjectLockConfig(GOVERNANCE, 1, DAYS))
                ok("set_object_lock_config()", "applied GOVERNANCE/1 day default (s3:PutBucketObjectLockConfiguration)")
            except Exception as exc:
                fail("set_object_lock_config()", str(exc))

            try:
                # Clear the bucket-default rule again before uploading —
                # otherwise it auto-applies WORM-protected retention to the
                # object on PUT, which then blocks the explicit
                # set_object_retention() call below with "WORM protected".
                # This still exercises PutBucketObjectLockConfiguration; it
                # just proves the round trip rather than leaving it live.
                client.delete_object_lock_config(lock_bucket)
                config_after_delete = client.get_object_lock_config(lock_bucket)
                if config_after_delete.mode is None:
                    ok("delete_object_lock_config()", "default rule cleared (confirmed via get)")
                else:
                    fail("delete_object_lock_config()", f"expected mode=None, got {config_after_delete.mode}")
            except Exception as exc:
                fail("delete_object_lock_config()", str(exc))

            try:
                client.put_object(lock_bucket, lock_key, io.BytesIO(payload), length=len(payload))
                ok(f"put_object('{lock_key}')", "uploaded to locked bucket")
            except Exception as exc:
                fail(f"put_object('{lock_key}')", str(exc))

            retain_until = datetime.utcnow() + timedelta(minutes=1)
            try:
                client.set_object_retention(lock_bucket, lock_key, Retention(GOVERNANCE, retain_until))
                ok("set_object_retention()", f"GOVERNANCE until {retain_until.isoformat()}Z (s3:PutObjectRetention)")
            except Exception as exc:
                fail("set_object_retention()", str(exc))

            try:
                retention_back = client.get_object_retention(lock_bucket, lock_key)
                if retention_back and retention_back.mode == GOVERNANCE:
                    ok("get_object_retention()", f"mode={retention_back.mode} (s3:GetObjectRetention)")
                else:
                    fail("get_object_retention()", f"unexpected: {retention_back}")
            except Exception as exc:
                fail("get_object_retention()", str(exc))

            try:
                client.enable_object_legal_hold(lock_bucket, lock_key)
                ok("enable_object_legal_hold()", "applied (s3:PutObjectLegalHold)")
            except Exception as exc:
                fail("enable_object_legal_hold()", str(exc))

            try:
                if client.is_object_legal_hold_enabled(lock_bucket, lock_key):
                    ok("is_object_legal_hold_enabled()", "True (s3:GetObjectLegalHold)")
                else:
                    fail("is_object_legal_hold_enabled()", "expected True, got False")
            except Exception as exc:
                fail("is_object_legal_hold_enabled()", str(exc))

            try:
                client.disable_object_legal_hold(lock_bucket, lock_key)
                ok("disable_object_legal_hold()", "removed so the object can be deleted below")
            except Exception as exc:
                fail("disable_object_legal_hold()", str(exc))

            try:
                stat = client.stat_object(lock_bucket, lock_key)
                errors = list(
                    client.remove_objects(
                        lock_bucket,
                        [DeleteObject(lock_key, stat.version_id)],
                        bypass_governance_mode=True,
                    )
                )
                if not errors:
                    ok(
                        "remove_objects(bypass_governance_mode=True)",
                        "GOVERNANCE retention bypassed (s3:BypassGovernanceRetention)",
                    )
                else:
                    fail("remove_objects(bypass_governance_mode=True)", str(errors))
            except Exception as exc:
                fail("remove_objects(bypass_governance_mode=True)", str(exc))

            try:
                client.remove_bucket(lock_bucket)
                ok(f"remove_bucket('{lock_bucket}')", "deleted")
            except Exception as exc:
                fail(f"remove_bucket('{lock_bucket}')", str(exc))

        warn(
            "s3:RestoreObject",
            "granted by ams-policy but not exercised here — MinIO object "
            "restore only applies to objects transitioned to a remote tier, "
            "which this single-node on-prem deployment does not configure",
        )

        # ==============================================================
        # 12. Least-Privilege Scope Boundary Test
        # ==============================================================
        section(12, "Least-Privilege Scope Boundary Test")

        if skip_negative_test:
            warn("Scope boundary test", "skipped (--skip-negative-test passed)")
        elif is_root_identity:
            warn(
                "Scope boundary test",
                "skipped — configured identity is the MinIO root user, which "
                "bypasses all policy scoping by design; this test only means "
                "something for a policy-scoped identity such as ams-backend-svc",
            )
        else:
            negative_bucket = f"check-minio-negative-{suffix}"
            try:
                client.make_bucket(negative_bucket)
                fail(
                    f"make_bucket('{negative_bucket}')",
                    "unexpectedly SUCCEEDED — the configured policy grants "
                    "CreateBucket beyond the documented 'arn:aws:s3:::ams*' "
                    "scope; review ams-policy",
                )
                try:
                    client.remove_bucket(negative_bucket)
                except Exception:
                    pass
            except S3Error as exc:
                if exc.code == "AccessDenied":
                    ok(
                        f"make_bucket('{negative_bucket}')",
                        "denied as expected (AccessDenied) — scope correctly enforced",
                    )
                else:
                    fail(f"make_bucket('{negative_bucket}')", f"unexpected error: {exc}")
            except Exception as exc:
                fail(f"make_bucket('{negative_bucket}')", str(exc))

        # ==============================================================
        # 13. MinIOStorageBackend Application-Layer Smoke Test
        # ==============================================================
        section(13, "MinIOStorageBackend Application-Layer Smoke Test")

        from apps.core.storage.minio_backend import MinIOStorageBackend

        backend_config = {
            "endpoint": host,
            "access_key": access_key,
            "secret_key": secret_key,
            "bucket_name": bucket,
            "secure": secure,
            "base_path": f"_check_minio/{suffix}",
            "auto_create_bucket": False,
        }

        storage = None
        try:
            storage = MinIOStorageBackend(backend_config)
            ok("MinIOStorageBackend instantiated")
        except Exception as exc:
            fail(
                "MinIOStorageBackend instantiated",
                f"{exc}  (if this is a TypeError about abstract methods, "
                "open_stream()/setup_cors() overrides are missing on the class)",
            )

        if storage is not None:
            backend_key = "smoke-test.txt"
            backend_payload = f"check-minio backend smoke test {suffix}".encode()

            try:
                storage.save(backend_key, io.BytesIO(backend_payload))
                ok("save()")
            except Exception as exc:
                fail("save()", str(exc))

            try:
                if storage.exists(backend_key):
                    ok("exists()", "True")
                else:
                    fail("exists()", "expected True, got False")
            except Exception as exc:
                fail("exists()", str(exc))

            try:
                size = storage.size(backend_key)
                if size == len(backend_payload):
                    ok("size()", f"{size} matches")
                else:
                    fail("size()", f"expected {len(backend_payload)}, got {size}")
            except Exception as exc:
                fail("size()", str(exc))

            try:
                meta = storage.get_metadata(backend_key)
                ok("get_metadata()", f"size={meta.size} content_type={meta.content_type}")
            except Exception as exc:
                fail("get_metadata()", str(exc))

            try:
                body = storage.open(backend_key)
                if body == backend_payload:
                    ok("open()", "content matches")
                else:
                    fail("open()", "content mismatch")
            except Exception as exc:
                fail("open()", str(exc))

            try:
                url = storage.get_signed_url(backend_key, expire_seconds=300)
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200 and resp.content == backend_payload:
                    ok("get_signed_url()", "200 OK, content matches")
                else:
                    fail("get_signed_url()", f"status={resp.status_code}")
            except Exception as exc:
                fail("get_signed_url()", str(exc))

            try:
                backend_public_url = storage.get_public_url(backend_key)
                ok("get_public_url()", backend_public_url)
            except Exception as exc:
                fail(
                    "get_public_url()",
                    f"{exc}  (if this is an AttributeError about self.secure/"
                    "self.endpoint, __init__ is not setting them)",
                )

            try:
                storage.delete(backend_key)
                ok("delete()")
            except Exception as exc:
                fail("delete()", str(exc))

        # ==============================================================
        # 14. Cleanup
        # ==============================================================
        section(14, "Cleanup")

        if skip_cleanup:
            warn("Skipping cleanup", "(--skip-cleanup passed)")
        else:
            # Every key touched above (key1/key2 deleted in section 8, key3/key4
            # left over from sections 9-10) was written while versioning had
            # been enabled-then-suspended on this bucket — under "Suspended",
            # plain remove_object() calls insert a version_id="null" delete
            # marker rather than truly removing the object, so remove_bucket()
            # would otherwise fail with BucketNotEmpty. Purge the null version
            # explicitly for each key (s3:DeleteObjectVersion, already granted
            # by ams-policy's AmsFullObjectAccess statement) before deleting
            # the bucket itself.
            for key in (key1, key2, key3, key4):
                try:
                    client.remove_object(test_bucket, key, version_id="null")
                except Exception:
                    pass

            try:
                client.remove_bucket(test_bucket)
                ok(f"remove_bucket('{test_bucket}')", "deleted (s3:DeleteBucket)")
            except Exception as exc:
                fail(f"remove_bucket('{test_bucket}')", str(exc))

        # ── Summary ───────────────────────────────────────────────────
        self._print_summary(passed, failed)

        if failed:
            raise CommandError(f"{failed} check(s) failed — see output above.")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _parse_endpoint(self, endpoint: str):
        """Split a full URL (http://minio:9000) into (host:port, secure)."""
        secure = endpoint.startswith("https://")
        host = endpoint.split("://", 1)[-1].rstrip("/")
        return host, secure

    def _print_summary(self, passed, failed):
        total = passed + failed
        self.stdout.write(f"\n{DIVIDER}")
        if failed == 0:
            self.stdout.write(self.style.SUCCESS(f"  PASSED  {passed} / {total} checks"))
        else:
            self.stdout.write(
                self.style.ERROR(f"  PASSED  {passed} / {total}  ({failed} FAILED)")
            )
        self.stdout.write(DIVIDER)
