import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


DIVIDER = "═" * 52


class Command(BaseCommand):
    help = (
        "Diagnose HashiCorp Vault connectivity and exercise every "
        "backend operation: env check, auth, token info, CRUD, "
        "versioning, listing, deletion, and token renewal."
    )

    # ------------------------------------------------------------------
    # CLI arguments
    # ------------------------------------------------------------------

    def add_arguments(self, parser):
        parser.add_argument(
            "--vault-addr",
            default=settings.HASHICORP_VAULT_URL,
            help="Vault server URL (default: settings.HASHICORP_VAULT_URL)",
        )
        parser.add_argument(
            "--mount-path",
            default=settings.HASHICORP_VAULT_MOUNT,
            help="KV v2 mount point (default: settings.HASHICORP_VAULT_MOUNT)",
        )
        parser.add_argument(
            "--test-prefix",
            default="cmd-diag",
            help="Path prefix for ephemeral test secrets (default: cmd-diag)",
        )
        parser.add_argument(
            "--skip-cleanup",
            action="store_true",
            help="Keep test secrets in Vault after the run",
        )

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def handle(self, *args, **options):
        vault_addr = options["vault_addr"]
        mount_path = options["mount_path"]
        prefix = options["test_prefix"].rstrip("/")
        skip_cleanup = options["skip_cleanup"]

        passed = 0
        failed = 0
        total_sections = 13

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
        self.stdout.write("  HashiCorp Vault Diagnostic — check_hashicorp_vault")
        self.stdout.write(DIVIDER)

        # ==============================================================
        # 1. Environment Variables
        # ==============================================================
        section(1, "Environment Variables")

        if vault_addr:
            ok("HASHICORP_VAULT_URL", vault_addr)
        else:
            fail("HASHICORP_VAULT_URL", "(not set — pass --vault-addr or set HASHICORP_VAULT_URL)")

        from apps.core.infrastructure.utils import get_infra_provider, ONPREMISE
        infra = get_infra_provider()
        if infra == ONPREMISE:
            ok("INFRA_PROVIDER", infra)
        else:
            warn("INFRA_PROVIDER", f"{infra!r} (expected 'onpremise' for HashiCorp; continuing anyway)")

        token     = settings.HASHICORP_VAULT_TOKEN
        role_id   = settings.HASHICORP_VAULT_ROLE_ID
        secret_id = settings.HASHICORP_VAULT_SECRET_ID

        if token:
            ok("Auth mode", "static HASHICORP_VAULT_TOKEN (set)")
        elif role_id and secret_id:
            ok("Auth mode", "AppRole  (HASHICORP_VAULT_ROLE_ID + HASHICORP_VAULT_SECRET_ID set)")
        else:
            fail(
                "Auth mode",
                "neither HASHICORP_VAULT_TOKEN nor HASHICORP_VAULT_ROLE_ID+HASHICORP_VAULT_SECRET_ID are set",
            )

        ok("HASHICORP_VAULT_MOUNT", mount_path)

        # ==============================================================
        # 2. Client Initialisation
        # ==============================================================
        section(2, "Client Initialisation")

        from apps.core.vault.hashicorp_backend import HashiCorpVaultBackend

        config = {"vault_url": vault_addr, "mount_path": mount_path}
        if token:
            config["token"] = token
        elif role_id and secret_id:
            config["role_id"] = role_id
            config["secret_id"] = secret_id

        backend = None
        try:
            backend = HashiCorpVaultBackend(config)
            ok("HashiCorpVaultBackend instantiated")
        except Exception as exc:
            fail("HashiCorpVaultBackend instantiation", str(exc))
            self._print_summary(passed, failed)
            raise CommandError("Aborting: cannot instantiate backend.")

        try:
            client = backend._get_client()
            if client.is_authenticated():
                ok("Vault authenticated")
            else:
                fail("Vault authenticated", "is_authenticated() returned False")
        except Exception as exc:
            fail("Vault authenticated", str(exc))
            self._print_summary(passed, failed)
            raise CommandError("Aborting: authentication failed.")

        # ==============================================================
        # 3. Token Information
        # ==============================================================
        section(3, "Token Information")

        try:
            info = client.auth.token.lookup_self()
            data = info.get("data", {})

            token_type = data.get("type", "unknown")
            ok("type", token_type)

            policies = data.get("policies", [])
            ok("policies", str(policies))

            period = data.get("period", 0)
            ttl = data.get("ttl", 0)

            if period:
                ok("period", f"{period}s")
                pct = (ttl / period * 100) if period else 0
                ok("ttl", f"{ttl}s  ({pct:.1f}% remaining)")
            else:
                ok("ttl", f"{ttl}s  (no period — static or TTL-based token)")

            creation_time = data.get("creation_time", "")
            if creation_time:
                ok("creation_time", str(creation_time))

        except Exception as exc:
            fail("Token lookup", str(exc))

        # ==============================================================
        # 4. Token Capabilities on Required Paths
        # ==============================================================
        section(4, "Token Capabilities on Required Paths")

        required_caps = {
            f"{mount_path}/data/*":     {"create", "read", "update", "delete", "list"},
            f"{mount_path}/metadata/*": {"read", "list", "delete"},
        }
        capabilities_ok = True
        try:
            paths = list(required_caps.keys())
            caps_resp = client.sys.get_capabilities(paths=paths)
            caps_data = caps_resp.get("data", caps_resp)
            for path, needed in required_caps.items():
                granted = set(caps_data.get(path, []))
                # "root" capability implies all permissions
                missing = needed - granted - {"root"}
                if "root" in granted or not missing:
                    ok(f"caps  {path}", f"granted: {sorted(granted)}")
                else:
                    fail(
                        f"caps  {path}",
                        f"missing: {sorted(missing)}  (granted: {sorted(granted)})",
                    )
                    capabilities_ok = False
        except Exception as exc:
            fail("capabilities_self()", str(exc))
            capabilities_ok = False

        if not capabilities_ok:
            self.stdout.write(self.style.WARNING(
                "\n  Policy fix — run these commands with a root/admin Vault token:\n"
                f"\n    vault policy write ams-policy - << 'POLICY'"
                f"\n    path \"{mount_path}/data/*\" {{ capabilities = [\"create\",\"read\",\"update\",\"delete\",\"list\"] }}"
                f"\n    path \"{mount_path}/metadata/*\" {{ capabilities = [\"read\",\"list\",\"delete\"] }}"
                f"\n    POLICY"
                f"\n"
                f"\n    vault write auth/approle/role/<your-role-name> token_policies=ams-policy"
                f"\n"
            ))

        # ==============================================================
        # 5. Connectivity Round-trip
        # ==============================================================
        section(5, "Connectivity Round-trip (set → get → delete)")

        try:
            result = backend.test_connection(raise_exception=True)
            if result:
                ok("test_connection()", "passed")
            else:
                fail("test_connection()", "returned False")
        except Exception as exc:
            fail("test_connection()", str(exc))

        # ==============================================================
        # 6. Secret Write — set_secret
        # ==============================================================
        section(6, "Secret Write — set_secret")

        path_str = f"{prefix}/test-string"
        path_dict = f"{prefix}/test-dict"
        path_list = f"{prefix}/test-list"

        original_str = "hello-vault-diagnostic"
        original_dict = {"host": "db.local", "port": 5432}
        original_list = ["read", "write", "delete"]

        for path, value, label in [
            (path_str, original_str, "string value"),
            (path_dict, original_dict, "dict value"),
            (path_list, original_list, "list value"),
        ]:
            try:
                uri = backend.set_secret(path, value)
                ok(f"set_secret('{path}')", f"→ {uri}")
            except Exception as exc:
                fail(f"set_secret('{path}')", str(exc))

        # ==============================================================
        # 7. Secret Read — get_secret
        # ==============================================================
        section(7, "Secret Read — get_secret")

        for path, original, label in [
            (path_str, original_str, "string"),
            (path_dict, json.dumps(original_dict), "dict (JSON)"),
            (path_list, json.dumps(original_list), "list (JSON)"),
        ]:
            try:
                value = backend.get_secret(path)
                if value == original:
                    ok(f"get_secret('{path}')", "value matches")
                else:
                    fail(f"get_secret('{path}')", f"mismatch: got {value!r}")
            except Exception as exc:
                fail(f"get_secret('{path}')", str(exc))

        # ==============================================================
        # 8. Secret Existence — secret_exists
        # ==============================================================
        section(8, "Secret Existence — secret_exists")

        try:
            exists = backend.secret_exists(path_str)
            if exists:
                ok(f"secret_exists('{path_str}')", "True")
            else:
                fail(f"secret_exists('{path_str}')", "expected True, got False")
        except Exception as exc:
            fail(f"secret_exists('{path_str}')", str(exc))

        ghost_path = f"{prefix}/does-not-exist"
        try:
            exists = backend.secret_exists(ghost_path)
            if not exists:
                ok(f"secret_exists('{ghost_path}')", "False (correctly absent)")
            else:
                fail(f"secret_exists('{ghost_path}')", "expected False, got True")
        except Exception as exc:
            fail(f"secret_exists('{ghost_path}')", str(exc))

        # ==============================================================
        # 9. Secret Metadata — get_secret_metadata
        # ==============================================================
        section(9, "Secret Metadata — get_secret_metadata")

        try:
            meta = backend.get_secret_metadata(path_str)
            ok("get_secret_metadata()", f"name={meta.name!r}  version={meta.version!r}  created_at={meta.created_at}")
            if meta.extra:
                ok("metadata.extra", str(meta.extra))
        except Exception as exc:
            fail("get_secret_metadata()", str(exc))

        # ==============================================================
        # 10. Versioning
        # ==============================================================
        section(10, "Versioning — multiple writes, version-specific read")

        v2_value = "version-two"
        v3_value = "version-three"

        for ver_label, val in [("v2", v2_value), ("v3", v3_value)]:
            try:
                backend.set_secret(path_str, val)
                ok(f"set_secret('{path_str}') — {ver_label} update")
            except Exception as exc:
                fail(f"set_secret update {ver_label}", str(exc))

        try:
            versions = backend.get_secret_versions(path_str)
            ok("get_secret_versions()", f"→ {versions}")
            if len(versions) >= 3:
                ok("version count", f"{len(versions)} versions (≥ 3)")
            else:
                fail("version count", f"expected ≥ 3, got {len(versions)}")
        except Exception as exc:
            fail("get_secret_versions()", str(exc))
            versions = []

        if versions:
            v1 = versions[0]
            try:
                val = backend.get_secret(path_str, version=v1)
                if val == original_str:
                    ok(f"get_secret(version='{v1}')", f"original value matches: {val!r}")
                else:
                    fail(f"get_secret(version='{v1}')", f"expected {original_str!r}, got {val!r}")
            except Exception as exc:
                fail(f"get_secret(version='{v1}')", str(exc))

        # ==============================================================
        # 11. List Secrets — list_secrets
        # ==============================================================
        section(11, "List Secrets — list_secrets")

        try:
            keys = backend.list_secrets(prefix=prefix)
            ok("list_secrets()", f"→ {keys}")
            expected_keys = {"test-string", "test-dict", "test-list"}
            found = {k.rstrip("/") for k in keys}
            if expected_keys.issubset(found):
                ok("expected keys present", str(expected_keys))
            else:
                missing = expected_keys - found
                fail("expected keys present", f"missing: {missing}")
        except Exception as exc:
            fail("list_secrets()", str(exc))

        # ==============================================================
        # 12. Deletion — delete_secret
        # ==============================================================
        section(12, "Deletion — delete_secret")

        if skip_cleanup:
            warn("Skipping deletion", "(--skip-cleanup passed)")
        else:
            for path in [path_str, path_dict, path_list]:
                try:
                    result = backend.delete_secret(path)
                    if result:
                        ok(f"delete_secret('{path}')", "True")
                    else:
                        fail(f"delete_secret('{path}')", "returned False")
                except Exception as exc:
                    fail(f"delete_secret('{path}')", str(exc))

            try:
                exists_after = backend.secret_exists(path_str)
                if not exists_after:
                    ok(f"secret_exists after delete", "False (confirmed gone)")
                else:
                    fail(f"secret_exists after delete", "still returns True")
            except Exception as exc:
                fail("secret_exists after delete", str(exc))

        # ==============================================================
        # 13. Token Renewal (AppRole periodic tokens only)
        # ==============================================================
        section(13, "Token Renewal (AppRole periodic tokens only)")

        token_period = getattr(backend, "_token_period", None)
        if not token_period:
            warn(
                "Skipped",
                "static VAULT_TOKEN in use — renewal applies to AppRole periodic tokens only",
            )
        else:
            try:
                renew_resp = client.auth.token.renew_self()
                new_ttl = renew_resp.get("auth", {}).get("lease_duration", 0)
                diff = abs(new_ttl - token_period)
                if diff <= 5:
                    ok("renew_self()", f"new ttl={new_ttl}s  (period={token_period}s — within 5s)")
                else:
                    fail(
                        "renew_self()",
                        f"new ttl={new_ttl}s differs from period={token_period}s by {diff}s",
                    )
            except Exception as exc:
                fail("renew_self()", str(exc))

        # ── Summary ───────────────────────────────────────────────────
        self._print_summary(passed, failed)

        if failed:
            raise CommandError(f"{failed} check(s) failed — see output above.")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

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
