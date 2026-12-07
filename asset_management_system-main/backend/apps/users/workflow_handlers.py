"""
Workflow handlers for the User entity.

Handles post-approval entity actions (create / update) by executing
entity mutations directly within the workflow handler instead of routing through
EntityActionService.
"""

import logging
from django.utils import timezone

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.multi_tenancy import transaction
from simple_history.utils import update_change_reason

from apps.users.models import UserProfile, UserRoleAssignment
from apps.workflows.enums import EventType
from apps.workflows.services.entity_handler import WorkflowEntityHandler
from apps.core.infrastructure.registry import get_management_client

User = get_user_model()
logger = logging.getLogger(__name__)


class UserWorkflowHandler(WorkflowEntityHandler):
    """
    Handler for User create / update workflow events.

    Registered entity_types
    -----------------------
    - 'user'
    """

    entity_types = ['user']

    @classmethod
    def get_workflow_serializer_class(cls):
        from apps.users.serializers import UserSerializer
        return UserSerializer

    @classmethod
    def get_entity_model_class(cls):
        return User

    @classmethod
    def validate_form_data(cls, form_data, event_type, reference_object=None, user=None, context=None):
        """
        Run the base validation (UserSerializer + any nested BU mappings),
        then add User-specific checks for `role_ids` and `profile` — keys
        consumed by `_create_user` / `_update_user` but not declared on
        UserSerializer.
        """
        from rest_framework.exceptions import ValidationError as DRFValidationError
        from apps.users.models import Role
        from apps.users.serializers import UserProfileSerializer

        errors: dict = {}

        try:
            super().validate_form_data(
                form_data=form_data,
                event_type=event_type,
                reference_object=reference_object,
                user=user,
                context=context,
            )
        except DRFValidationError as e:
            detail = e.detail
            if isinstance(detail, dict):
                errors.update(detail)
            else:
                errors['__all__'] = detail

        role_ids = form_data.get('role_ids') or form_data.get('roles')
        if role_ids:
            if not isinstance(role_ids, list):
                errors['role_ids'] = ["Expected a list of role IDs."]
            else:
                found = set(
                    str(rid) for rid in Role.objects.filter(id__in=role_ids).values_list('id', flat=True)
                )
                missing = [str(r) for r in role_ids if str(r) not in found]
                if missing:
                    errors['role_ids'] = [f"Unknown role IDs: {missing}"]

        profile = form_data.get('profile')
        if profile is not None:
            if not isinstance(profile, dict):
                errors['profile'] = ["Expected an object."]
            else:
                profile_ser = UserProfileSerializer(data=profile)
                if not profile_ser.is_valid():
                    errors['profile'] = profile_ser.errors

        if errors:
            raise DRFValidationError(errors)

    @classmethod
    def handle_approval(cls, workflow_transaction) -> bool:
        event_type = workflow_transaction.workflow_template.event_type
        form_data = workflow_transaction.form_data
        user = workflow_transaction.initiator

        if event_type == EventType.CREATE:
            invitation = cls.create_entity(form_data, user)
            created_user = User.objects.filter(id=invitation.get('local_user_id')).first()
            if created_user:
                workflow_transaction.assign_reference_object(created_user)
            else:
                logger.warning(
                    "UserWorkflowHandler: created user not found locally "
                    "(local_user_id=%s).",
                    invitation.get('local_user_id'),
                )
        elif event_type == EventType.UPDATE:
            instance = User.objects.get(id=workflow_transaction.ref_object_id)
            cls.update_entity(instance, form_data, user)
        elif event_type == EventType.DELETE:
            logger.warning(
                "UserWorkflowHandler.handle_approval: DELETE event_type is not "
                "implemented for User workflows (transaction %s).",
                workflow_transaction.transaction_id,
            )
        else:
            logger.warning(
                "UserWorkflowHandler.handle_approval: unhandled event_type '%s'.",
                event_type,
            )

        return True

    @classmethod
    def handle_rejection(cls, workflow_transaction) -> bool:
        logger.info(
            "User workflow %s rejected — no entity state change required.",
            workflow_transaction.transaction_id,
        )
        return True

    @classmethod
    def handle_without_wftemplate(cls, entity_instance) -> bool:
        logger.debug(
            "UserWorkflowHandler.handle_without_wftemplate called — "
            "direct entity action expected to be handled by the view."
        )
        return True

    @classmethod
    def create_entity(cls, form_data, user):
        # No transaction.atomic here — _create_user_entity calls Auth0 (not transactional).
        # invite_user_to_org() handles its own compensating cleanup on failure.
        return cls._create_user_entity(form_data, user)

    @classmethod
    @transaction.atomic
    def update_entity(cls, instance, form_data, user):
        return cls._apply_user_update(instance, form_data, user)

    @classmethod
    def _create_user(cls, workflow_transaction, form_data, user):
        # No transaction.atomic — Auth0 call inside cannot be rolled back.
        return cls._create_user_entity(form_data, user)

    @classmethod
    def _create_user_entity(cls, form_data, user):
        try:
            email = form_data.get("email")
            first_name = form_data.get("first_name")
            last_name = form_data.get("last_name")
            company_id = form_data.get("company")
            org_id = form_data.get("org_id")
            employee_id = form_data.get('employee_id', None)
            phone_number = form_data.get('phone_number', '')
            reporting_manager = form_data.get('reporting_manager', None)
            role_id = form_data.get('role', None)
            language = form_data.get('language', None)
            password = form_data.get('password', None)
            has_app_access = form_data.get('has_app_access', True)
            name = f"{first_name} {last_name}"

            if not role_id:
                # Every user must enter the system with a role (VAMSG-1798).
                # Auth0UserInviteSerializer already requires it; this also
                # covers approval requests submitted before that check existed.
                raise ValidationError(_("Role is required."))

            if not has_app_access:
                # No login profile is created for this user at all: no IdP
                # account, no invite, no password. This branch intentionally
                # never reaches user_creation_mode/password logic below, and
                # never calls _create_user_direct / provision_idp_account /
                # invite_user_to_org / any Auth0/Authentik lookup — those are
                # left completely untouched.
                idp_client = get_management_client()
                local_user, _created = idp_client._create_local_invite_user(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    org_id=org_id,
                    role_id=role_id,
                    language=language,
                    inviter_user=user,
                    employee_id=employee_id,
                    phone_number=phone_number,
                    reporting_manager_id=reporting_manager,
                )
                # _create_local_invite_user is a local-DB-only helper (no
                # external IdP call) that defaults new rows to is_active=False
                # for the pending-invite case. Override: this user must stay
                # visible in "complete list" pickers (e.g. Asset "Assigned
                # To"), which filter on is_active=True, even though they have
                # no login. invite_status is intentionally left at its
                # default (None) — no invite is ever pending for this user —
                # and invitation_sent_at is cleared for the same reason.
                local_user.has_app_access = False
                local_user.is_active = True
                local_user.invitation_sent_at = None
                local_user.save(update_fields=['has_app_access', 'is_active', 'invitation_sent_at'])
                logger.info(
                    "User created without application access (no login profile): %s id=%s",
                    email, local_user.id,
                )
                return {'id': None, 'local_user_id': str(local_user.id)}

            from apps.core.infrastructure.utils import is_onprem
            from apps.company.models import Company
            from apps.multi_tenancy.helper import get_user_creation_mode
            from apps.multi_tenancy.enums import UserCreationMode

            company = Company.objects.filter(id=company_id).first() if company_id else None
            mode = get_user_creation_mode(company)

            # Server-side enforcement of the org's user_creation_mode — the
            # frontend hides/shows the password field accordingly, but this is
            # the authoritative check (also covers the on-prem lock, since
            # get_user_creation_mode() resolves to a schema hard-locked to
            # 'direct' there).
            if password and mode == UserCreationMode.INVITE:
                raise ValidationError(_("Direct user creation is not enabled for this organization."))
            if not password and mode == UserCreationMode.DIRECT:
                raise ValidationError(_("This organization requires a password to create users directly."))

            if password:
                return cls._create_user_direct(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password=password,
                    org_id=org_id,
                    role_id=role_id,
                    language=language,
                    employee_id=employee_id,
                    phone_number=phone_number,
                    reporting_manager=reporting_manager,
                    inviter_user=user,
                )

            if is_onprem():
                # On-prem: create local User record only — no IDP API call at invite time.
                # Admin must separately provision the user in Authentik.
                # On first Authentik login, AuthentikMiddleware links their OIDC sub to auth0_user_id.
                idp_client = get_management_client()  # → AuthentikManagementClient (delegates to local DB)
                local_user, _created = idp_client._create_local_invite_user(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    org_id=org_id,
                    role_id=role_id,
                    language=language,
                    inviter_user=user,
                    employee_id=employee_id,
                    phone_number=phone_number,
                    reporting_manager_id=reporting_manager,
                )
                local_user.is_active = True
                local_user.invite_status = User.InviteStatus.INVITE_SENT
                local_user.save(update_fields=['is_active', 'invite_status'])
                logger.info(
                    "On-prem user created locally (no Auth0 invite): %s id=%s",
                    email, local_user.id,
                )
                return {'id': None, 'local_user_id': str(local_user.id)}

            logger.info(
                "Auth0 user invitation attempt",
                extra={
                    "email": email,
                    "org_id": org_id,
                    "company_id": company_id,
                    "action": "auth0_user_invite_attempt",
                },
            )

            # Cloud: invite via identity provider (Auth0 on cloud)
            idp_client = get_management_client()  # → Auth0ManagementClient on cloud
            inviter_email = "admin@ams.com"
            if user and hasattr(user, 'email'):
                inviter_email = user.email

            kwargs = {
                'employee_id': employee_id,
                'phone_number': phone_number,
                'language': language,
                'reporting_manager_id': reporting_manager,
                'role_id': role_id,
            }

            invitation = idp_client.invite_user_to_org(
                email=email,
                name=name,
                org_id=org_id,
                company_id=company_id,
                inviter_email=inviter_email,
                role_name='user',
                first_name=first_name,
                last_name=last_name,
                inviter_user=user,
                **kwargs,
            )

            logger.info(
                "Auth0 user invited successfully",
                extra={
                    "email": email,
                    "invitation_id": invitation.get('id'),
                    "local_user_id": invitation.get('local_user_id'),
                    "org_id": org_id,
                    "company_id": company_id,
                    "action": "auth0_user_invite_success",
                },
            )
            logger.info(
                f"Auth0 User invited after workflow approval: {invitation.get('local_user_id')}"
            )
            return invitation

        except ValidationError:
            raise

        except ValueError as e:
            logger.error(
                f"Auth0 user invitation failed (ValueError): {str(e)}",
                extra={
                    "email": email,
                    "action": "auth0_user_invite_error",
                    "error_type": "ValueError",
                    "error": str(e),
                },
            )
            raise ValidationError(_(f"error: {str(e)}"))

        except Exception as e:
            logger.error(
                f"Auth0 user invitation failed: {str(e)}",
                extra={
                    "email": email,
                    "action": "auth0_user_invite_error",
                    "error": str(e),
                },
            )
            raise ValidationError(_(f"Auth0 user invitation failed: {str(e)}"))

    @classmethod
    def _create_user_direct(cls, *, email, first_name, last_name, password, org_id,
                             role_id, language, employee_id, phone_number,
                             reporting_manager, inviter_user):
        """
        Direct user creation: the admin sets the password up front, the user is
        active immediately — no email invite is sent. Reuses the same local-User
        creation helper the invite path uses, then activates and provisions the
        identity-provider account via provision_idp_account(), the same
        Auth0/Authentik branch the invite-acceptance flow uses.
        """
        from apps.users.services.invitation_service import provision_idp_account
        from apps.users.models import Role

        idp_client = get_management_client()
        local_user, _created = idp_client._create_local_invite_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            org_id=org_id,
            role_id=role_id,
            language=language,
            inviter_user=inviter_user,
            employee_id=employee_id,
            phone_number=phone_number,
            reporting_manager_id=reporting_manager,
        )

        role = Role.objects.filter(id=role_id).first() if role_id else None

        local_user.set_password(password)
        local_user.is_active = True
        # No invite email is sent for direct creation; INVITE_SENT here just
        # mirrors the existing convention (see the on-prem invite branch above)
        # of using it to mean "no further invite action is pending".
        local_user.invite_status = User.InviteStatus.INVITE_SENT
        local_user.save(update_fields=['password', 'is_active', 'invite_status'])

        provision_idp_account(local_user, password, role=role)

        logger.info(
            "User created directly (no invite sent): %s id=%s",
            email, local_user.id,
        )
        return {'id': None, 'local_user_id': str(local_user.id)}

    @classmethod
    @transaction.atomic
    def _update_user(cls, workflow_transaction, form_data, user):
        try:
            existing_user = User.objects.get(id=workflow_transaction.ref_object_id)
            return cls._apply_user_update(existing_user, form_data, user)
        except User.DoesNotExist:
            logger.error(f"User not found: {workflow_transaction.ref_object_id}")
            raise ValidationError(_(f"User not found: {workflow_transaction.ref_object_id}"))
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            raise ValidationError(_(f"Error updating user: {str(e)}"))

    @classmethod
    def _apply_user_update(cls, existing_user, form_data, user):
        try:
            if "first_name" in form_data:
                existing_user.first_name = form_data.get("first_name")
            if "last_name" in form_data:
                existing_user.last_name = form_data.get("last_name")
            if "employee_id" in form_data:
                existing_user.employee_id = form_data.get("employee_id")
            if "position" in form_data:
                existing_user.position = form_data.get("position")
            if "phone_number" in form_data:
                existing_user.phone_number = form_data.get("phone_number")
            if "reporting_manager" in form_data:
                existing_user.reporting_manager_id = form_data.get("reporting_manager")
            if "is_active" in form_data:
                existing_user.is_active = form_data.get("is_active")

            existing_user.updated_by = user

            role_ids = form_data.pop('role_ids', [])
            UserRoleAssignment.objects.filter(user=existing_user).delete()
            for role_id in role_ids:
                UserRoleAssignment.objects.create(
                    user=existing_user,
                    role_id=role_id,
                    created_at=timezone.now(),
                    created_by=user,
                )

            profile_data = form_data.pop("profile", None)
            if profile_data:
                profile, _created = UserProfile.objects.get_or_create(user=existing_user)
                for attr, value in profile_data.items():
                    setattr(profile, attr, value)
                profile.save()

            change_reason = form_data.pop("change_reason", None)
            existing_user.save()

            if change_reason:
                update_change_reason(existing_user, change_reason)

            logger.info(f"User updated after workflow approval: {existing_user.id}")
            return existing_user
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            raise ValidationError(_(f"Error updating user: {str(e)}"))
