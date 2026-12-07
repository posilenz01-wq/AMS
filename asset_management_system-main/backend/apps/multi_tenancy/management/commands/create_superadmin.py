from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.infrastructure.registry import get_management_client
from apps.core.infrastructure.utils import is_onprem
from apps.core.utils.helper import split_authentik_identifiers
from apps.multi_tenancy.models import AdminUser
from middleware.authentik_management import ADMIN_GROUP_NAME


class Command(BaseCommand):
    help = "Create a super admin user (superuser) with email and password."

    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, required=True, help='Super admin email')
        parser.add_argument('--password', type=str, required=True, help='Super admin password')
        parser.add_argument('--first_name', type=str, default='Super', help='First name')
        parser.add_argument('--last_name', type=str, default='Admin', help='Last name')

    def handle(self, *args, **options):
        email = options['email']
        password = options['password']
        first_name = options['first_name']
        last_name = options['last_name']

        self.stdout.write(self.style.WARNING(
            "WARNING: Creating a super admin user via command line can pose security risks."
        ))

        if AdminUser.objects.filter(email=email, is_superuser=True).exists():
            self.stdout.write(self.style.WARNING(f"Super admin with email {email} already exists."))
            return

        # Always provision through the identity provider: fetch the existing user by
        # email or create it (and bind any provider-specific membership). The provider
        # identity is never supplied manually.
        auth0_user_id, idp_reference = self._provision_idp_user(email, password, first_name, last_name)

        user = AdminUser.objects.create_superuser(
            email=email,
            username=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            auth0_user_id=auth0_user_id,
            idp_reference=idp_reference,
        )
        self.stdout.write(self.style.SUCCESS(
            f"Super admin created: {user.email} (provider user id: {auth0_user_id})"
        ))

    def _provision_idp_user(self, email, password, first_name, last_name):
        """
        Get or create the admin's identity in the configured identity provider
        (Authentik on-prem, Auth0 on cloud) and return ``(auth0_user_id, idp_reference)``
        to store locally: ``auth0_user_id`` is the login subject (Authentik uuid /
        Auth0 user_id) and ``idp_reference`` is the Authentik integer pk (``None`` for
        Auth0). Raises CommandError on failure so the caller never creates a local
        superadmin without a matching IDP identity.
        """
        idp_client = get_management_client()

        try:
            if is_onprem():
                return self._provision_authentik_user(idp_client, email, password, first_name, last_name)
            return self._provision_auth0_user(idp_client, email, password, first_name, last_name)
        except CommandError:
            raise
        except Exception as exc:
            raise CommandError(
                f"Failed to provision admin user in identity provider: {exc}"
            )

    def _provision_authentik_user(self, idp_client, email, password, first_name, last_name):
        name = f"{first_name} {last_name}".strip()

        authentik_user = idp_client.get_auth0_user_by_email(email)
        if authentik_user:
            self.stdout.write(f"Found existing Authentik user for {email}, reusing.")
        else:
            authentik_user = idp_client.create_user(email=email, password=password, name=name)
            self.stdout.write(f"Created new Authentik user for {email}.")

        admin_group = idp_client.get_group_by_name(ADMIN_GROUP_NAME)
        if not admin_group:
            raise CommandError(
                f"Authentik group '{ADMIN_GROUP_NAME}' not found. Create it first — "
                "see docs/onprem/authentik_initial_setup.md, Step 5."
            )
        idp_client.assign_user_to_organization(
            auth0_user_id=str(authentik_user['pk']),
            auth0_org_id=admin_group['id'],
        )

        # The OIDC provider's Subject Mode is "Based on the User's UUID" (see
        # docs/onprem/authentik_initial_setup.md), so the token's 'sub' claim —
        # which Admin Portal login matches against auth0_user_id — is the
        # user's uuid. The integer pk (used for group membership above and later
        # CRUD/group calls) is stored separately in idp_reference.
        return split_authentik_identifiers(authentik_user)

    def _provision_auth0_user(self, idp_client, email, password, first_name, last_name):
        auth0_user = idp_client.get_auth0_user_by_email(email)
        if auth0_user:
            self.stdout.write(f"Found existing Auth0 user for {email}, reusing.")
        else:
            auth0_user = idp_client.create_auth0_user(
                email=email, password=password, first_name=first_name, last_name=last_name
            )
            self.stdout.write(f"Created new Auth0 user for {email}.")

        # Auth0 uses a single identifier; idp_reference is unused on cloud.
        return auth0_user['user_id'], None
