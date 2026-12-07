import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


DIVIDER = "═" * 52


class Command(BaseCommand):
    help = (
        "Diagnose Authentik connectivity and exercise every "
        "AuthentikManagementClient operation: env check, API auth, "
        "JWKS reachability, token validation contract, user/group CRUD, "
        "membership, invitation flow, and role/WAAD stub contracts."
    )

    # ------------------------------------------------------------------
    # CLI arguments
    # ------------------------------------------------------------------

    def add_arguments(self, parser):
        parser.add_argument(
            "--test-email",
            default="check-authentik-diag@example.com",
            help="Email used for the ephemeral test user (default: check-authentik-diag@example.com)",
        )
        parser.add_argument(
            "--send-invitation",
            action="store_true",
            help="Actually send a real Authentik enrollment invitation email to --test-email",
        )
        parser.add_argument(
            "--skip-cleanup",
            action="store_true",
            help="Keep the test user/group in Authentik (and local DB, if --send-invitation) after the run",
        )

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def handle(self, *args, **options):
        test_email = options["test_email"]
        send_invitation = options["send_invitation"]
        skip_cleanup = options["skip_cleanup"]

        passed = 0
        failed = 0
        total_sections = 12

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
        self.stdout.write("  Authentik Diagnostic — check_authentik")
        self.stdout.write(DIVIDER)

        # ==============================================================
        # 1. Environment Variables
        # ==============================================================
        section(1, "Environment Variables")

        authentik_url = settings.AUTHENTIK_URL
        api_token = settings.AUTHENTIK_API_TOKEN
        invitation_flow = settings.AUTHENTIK_INVITATION_FLOW
        jwks_endpoint = settings.OIDC_OP_JWKS_ENDPOINT
        client_id = settings.OIDC_RP_CLIENT_ID
        issuer = settings.OIDC_OP_ISSUER

        if authentik_url:
            ok("AUTHENTIK_URL", authentik_url)
        else:
            fail("AUTHENTIK_URL", "(not set)")

        if api_token:
            ok("AUTHENTIK_API_TOKEN", "(set)")
        else:
            fail("AUTHENTIK_API_TOKEN", "(not set)")

        ok("AUTHENTIK_INVITATION_FLOW", invitation_flow)

        if jwks_endpoint:
            ok("OIDC_OP_JWKS_ENDPOINT", jwks_endpoint)
        else:
            fail("OIDC_OP_JWKS_ENDPOINT", "(not set)")

        if client_id:
            ok("OIDC_RP_CLIENT_ID", client_id)
        else:
            warn("OIDC_RP_CLIENT_ID", "(not set — audience verification will be skipped)")

        if issuer:
            ok("OIDC_OP_ISSUER", issuer)
        else:
            warn("OIDC_OP_ISSUER", "(not set — issuer verification will be skipped)")

        from apps.core.infrastructure.utils import get_infra_provider, ONPREMISE
        infra = get_infra_provider()
        if infra == ONPREMISE:
            ok("INFRA_PROVIDER", infra)
        else:
            warn("INFRA_PROVIDER", f"{infra!r} (expected 'onpremise' for Authentik; continuing anyway)")

        # ==============================================================
        # 2. Client Initialisation
        # ==============================================================
        section(2, "Client Initialisation")

        from middleware.authentik_management import AuthentikManagementClient

        client = AuthentikManagementClient()
        if client.base_url and client.api_token:
            ok("AuthentikManagementClient instantiated", f"base_url={client.base_url}")
        else:
            fail("AuthentikManagementClient instantiated", "base_url or api_token missing")
            self._print_summary(passed, failed)
            raise CommandError("Aborting: client is not configured.")

        # ==============================================================
        # 3. Management API Connectivity
        # ==============================================================
        section(3, "Management API Connectivity")

        try:
            result = client._api("GET", "core/users/", params={"page_size": 1})
            ok("GET core/users/", f"count={result.get('count', '?')}")
        except Exception as exc:
            fail("GET core/users/", str(exc))
            self._print_summary(passed, failed)
            raise CommandError("Aborting: management API is unreachable or token is invalid.")

        # ==============================================================
        # 4. OIDC / JWKS Reachability
        # ==============================================================
        section(4, "OIDC / JWKS Reachability")

        if not jwks_endpoint:
            warn("Skipped", "OIDC_OP_JWKS_ENDPOINT is not set")
        else:
            try:
                resp = requests.get(jwks_endpoint, timeout=10)
                resp.raise_for_status()
                jwks = resp.json()
                keys = jwks.get("keys", [])
                if keys:
                    kids = [k.get("kid") for k in keys]
                    ok("JWKS fetch", f"{len(keys)} key(s): {kids}")
                else:
                    fail("JWKS fetch", "response has no 'keys'")
            except Exception as exc:
                fail("JWKS fetch", str(exc))

        # ==============================================================
        # 5. Token Validation Contract (negative path)
        # ==============================================================
        section(5, "Token Validation Contract")

        from rest_framework.exceptions import AuthenticationFailed
        from middleware.authentik import _validate_oidc_token

        try:
            _validate_oidc_token("not-a-valid-jwt")
            fail("_validate_oidc_token(garbage)", "expected AuthenticationFailed, none raised")
        except AuthenticationFailed as exc:
            ok("_validate_oidc_token(garbage)", f"correctly raised AuthenticationFailed: {exc}")
        except Exception as exc:
            fail("_validate_oidc_token(garbage)", f"raised unexpected {type(exc).__name__}: {exc}")

        warn(
            "Positive-path validation not tested",
            "requires a live Authentik login to obtain a real signed token",
        )

        # ==============================================================
        # 6. User CRUD Round-trip
        # ==============================================================
        section(6, "User CRUD Round-trip")

        user_id = None
        try:
            user = client.create_user(email=test_email, name="Check Authentik Diagnostic")
            user_id = user["user_id"]
            ok("create_user()", f"user_id={user_id}")
        except Exception as exc:
            fail("create_user()", str(exc))

        if user_id:
            try:
                fetched = client.get_user_by_id(user_id)
                if fetched.get("email") == test_email:
                    ok("get_user_by_id()", f"email matches: {test_email}")
                else:
                    fail("get_user_by_id()", f"email mismatch: got {fetched.get('email')!r}")
            except Exception as exc:
                fail("get_user_by_id()", str(exc))

            try:
                found = client.get_auth0_user_by_email(test_email)
                if found and found.get("user_id") == user_id:
                    ok("get_auth0_user_by_email()", f"found user_id={found.get('user_id')}")
                else:
                    fail("get_auth0_user_by_email()", f"unexpected result: {found}")
            except Exception as exc:
                fail("get_auth0_user_by_email()", str(exc))

            try:
                available = client.check_user_availability(test_email)
                if available is False:
                    ok("check_user_availability()", "False (correctly taken)")
                else:
                    fail("check_user_availability()", f"expected False, got {available}")
            except Exception as exc:
                fail("check_user_availability()", str(exc))

            try:
                client.update_user_by_id(user_id, {"name": "Check Authentik Diagnostic (Updated)"})
                ok("update_user_by_id()", "patched name")
            except Exception as exc:
                fail("update_user_by_id()", str(exc))
        else:
            warn("Skipping remaining User CRUD checks", "create_user() failed")

        # ==============================================================
        # 7. Organization (Group) CRUD Round-trip
        # ==============================================================
        section(7, "Organization (Group) CRUD Round-trip")

        org_id = None
        try:
            group = client.create_organization(
                "check-authentik-diag", "Check Authentik Diagnostic Org"
            )
            org_id = str(group["pk"])
            ok("create_organization()", f"org_id={org_id}")
        except Exception as exc:
            fail("create_organization()", str(exc))

        if org_id:
            try:
                fetched_org = client.get_organization(org_id)
                if fetched_org.get("id") == org_id:
                    ok("get_organization()", f"id matches: {org_id}")
                else:
                    fail("get_organization()", f"unexpected result: {fetched_org}")
            except Exception as exc:
                fail("get_organization()", str(exc))

            try:
                exists = client.organization_exists(org_id)
                if exists:
                    ok("organization_exists()", "True")
                else:
                    fail("organization_exists()", "expected True, got False")
            except Exception as exc:
                fail("organization_exists()", str(exc))

            try:
                listing = client.list_organizations(per_page=100)
                found = any(o["id"] == org_id for o in listing.get("organizations", []))
                if found:
                    ok("list_organizations()", "test group present")
                else:
                    fail("list_organizations()", "test group not found in listing")
            except Exception as exc:
                fail("list_organizations()", str(exc))
        else:
            warn("Skipping remaining Organization checks", "create_organization() failed")

        # ==============================================================
        # 8. User ↔ Organization Membership
        # ==============================================================
        section(8, "User ↔ Organization Membership")

        if user_id and org_id:
            try:
                client.assign_user_to_organization(user_id, org_id)
                ok("assign_user_to_organization()")
            except Exception as exc:
                fail("assign_user_to_organization()", str(exc))

            try:
                members = client.list_organization_members(org_id)
                if any(m["user_id"] == user_id for m in members):
                    ok("list_organization_members()", "test user present")
                else:
                    fail("list_organization_members()", f"test user not found: {members}")
            except Exception as exc:
                fail("list_organization_members()", str(exc))

            try:
                orgs = client.get_user_organizations(user_id)
                if any(o["id"] == org_id for o in orgs):
                    ok("get_user_organizations()", "test group present")
                else:
                    fail("get_user_organizations()", f"test group not found: {orgs}")
            except Exception as exc:
                fail("get_user_organizations()", str(exc))

            try:
                client.remove_user_from_organization(org_id, user_id)
                ok("remove_user_from_organization()")
            except Exception as exc:
                fail("remove_user_from_organization()", str(exc))

            try:
                members_after = client.list_organization_members(org_id)
                if not any(m["user_id"] == user_id for m in members_after):
                    ok("membership after removal", "confirmed gone")
                else:
                    fail("membership after removal", "test user still listed")
            except Exception as exc:
                fail("membership after removal", str(exc))
        else:
            warn("Skipping Membership checks", "missing user_id or org_id from earlier sections")

        # ==============================================================
        # 9. Invitation Flow
        # ==============================================================
        section(9, "Invitation Flow")

        local_user = None
        if not send_invitation:
            warn("Skipped", "pass --send-invitation to send a real enrollment email")
        else:
            from django.contrib.auth import get_user_model

            User = get_user_model()
            try:
                local_user = User.objects.create(
                    email=test_email,
                    first_name="Check",
                    last_name="Authentik Diagnostic",
                    is_active=False,
                )
                result = client._send_authentik_invitation(
                    local_user, test_email, "Check Authentik Diagnostic"
                )
                ok("_send_authentik_invitation()", f"invitation id={result.get('id')}")
            except Exception as exc:
                fail("_send_authentik_invitation()", str(exc))

        # ==============================================================
        # 10. Role / WAAD Stub Contracts
        # ==============================================================
        section(10, "Role / WAAD Stub Contracts")

        stub_checks = [
            ("assign_role('x', 'y')", lambda: client.assign_role("x", "y"), True),
            ("get_role_id('admin')", lambda: client.get_role_id("admin"), None),
            ("list_roles()", lambda: client.list_roles(), {"roles": []}),
            ("get_admin_role_id()", lambda: client.get_admin_role_id(), None),
            ("list_waad_connections()", lambda: client.list_waad_connections(), {"connections": []}),
            ("connection_name_availability('x')", lambda: client.connection_name_availability("x"), True),
            ("organization_slug_availability('x')", lambda: client.organization_slug_availability("x"), True),
        ]
        for label, func, expected in stub_checks:
            try:
                result = func()
                if result == expected:
                    ok(label, f"→ {result!r}")
                else:
                    fail(label, f"expected {expected!r}, got {result!r}")
            except Exception as exc:
                fail(label, str(exc))

        try:
            client.create_waad_connection({})
            fail("create_waad_connection({})", "expected NotImplementedError, none raised")
        except NotImplementedError:
            ok("create_waad_connection({})", "correctly raised NotImplementedError")
        except Exception as exc:
            fail("create_waad_connection({})", f"raised unexpected {type(exc).__name__}: {exc}")

        # ==============================================================
        # 11. Admin Users
        # ==============================================================
        section(11, "Admin Users")

        try:
            admins = client.list_admin_users(per_page=5)
            ok("list_admin_users()", f"total={admins.get('total', '?')}")
        except Exception as exc:
            fail("list_admin_users()", str(exc))

        # ==============================================================
        # 12. Cleanup
        # ==============================================================
        section(12, "Cleanup")

        if skip_cleanup:
            warn("Skipping cleanup", "(--skip-cleanup passed)")
        else:
            if org_id:
                try:
                    client.delete_organization(org_id)
                    ok(f"delete_organization('{org_id}')")
                except Exception as exc:
                    fail(f"delete_organization('{org_id}')", str(exc))

                try:
                    if not client.organization_exists(org_id):
                        ok("organization_exists after delete", "False (confirmed gone)")
                    else:
                        fail("organization_exists after delete", "still returns True")
                except Exception as exc:
                    fail("organization_exists after delete", str(exc))

            if user_id:
                try:
                    client.delete_user(user_id)
                    ok(f"delete_user('{user_id}')")
                except Exception as exc:
                    fail(f"delete_user('{user_id}')", str(exc))

                try:
                    client.get_user_by_id(user_id)
                    fail("get_user_by_id after delete", "user still exists")
                except Exception:
                    ok("get_user_by_id after delete", "confirmed gone (raised as expected)")

            if local_user is not None:
                try:
                    local_user.delete()
                    ok("local diagnostic User row deleted")
                except Exception as exc:
                    fail("local diagnostic User row deletion", str(exc))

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
