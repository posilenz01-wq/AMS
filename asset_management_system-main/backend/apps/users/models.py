"""
Models for the users app.
"""

import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyManager
from apps.core.models import PhoneNumberField
from apps.custom_forms.mixins import SystemFieldMixin


class UserManager(BaseUserManager):
    """
    Custom user manager for the User model.
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular user with the given email and password.

        Args:
            email: The user's email address.
            password: The user's password.
            **extra_fields: Additional fields for the user.

        Returns:
            User: The created user.
        """
        if not email:
            raise ValueError(_("The Email field must be set"))
        email = self.normalize_email(email)
        
        # Set username to email if not provided to avoid unique constraint violations
        if 'username' not in extra_fields:
            extra_fields['username'] = email
            
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a superuser with the given email and password.

        Args:
            email: The user's email address.
            password: The user's password.
            **extra_fields: Additional fields for the user.

        Returns:
            User: The created superuser.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))

        return self.create_user(email, password, **extra_fields)


class User(SystemFieldMixin, AbstractUser):
    """
    Custom user model for the Asset Management System.
    Uses UUID as primary key instead of auto-incrementing ID.
    """

    # Drives is_mandatory for the bulk-upload template's required-header
    # highlighting (see BUModelFieldMapper.get_entity_field_mapping). phone_number
    # is declared here because the column is nullable at the DB level — legacy
    # rows predate the requirement — so schema inference alone would treat it as
    # optional, while user *creation* has always required it (enforced by
    # Auth0UserInviteSerializer and the invite form's validation schema).
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "email", "label": "Email", "is_mandatory": True},
        {"slug": "first_name", "label": "First Name", "is_mandatory": True},
        {"slug": "last_name", "label": "Last Name", "is_mandatory": False},
        {"slug": "phone_number", "label": "Phone Number", "is_mandatory": True},
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("email address"), unique=True)
    phone_number = PhoneNumberField(_("phone number"), max_length=20, blank=True, null=True)
    position = models.CharField(_("position"), max_length=100, blank=True)
    employee_id = models.CharField(_("employee ID"), max_length=50, blank=True)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="users",
        verbose_name=_("Company"),
        help_text=_("The company this user belongs to"),
    )
    reporting_manager = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='direct_reports',
        verbose_name=_("reporting manager"),
        help_text=_("The user's direct manager in the reporting hierarchy")
    )

    
    class InviteStatus(models.TextChoices):
        PENDING_INVITE = 'pending_invite', 'Pending Invite'
        INVITE_SENT = 'invite_sent', 'Invite Sent'
        INVITE_FAILED = 'invite_failed', 'Invite Failed'

    # Auth0 fields
    auth0_user_id = models.CharField(
        _("Auth0 user ID"),
        max_length=255,
        blank=True,
        null=True,
        unique=True,
    )
    idp_reference = models.CharField(
        _("IDP reference"),
        max_length=255,
        blank=True,
        null=True,
    )
    has_app_access = models.BooleanField(
        _("Has app access"),
        default=True,
        help_text=_("Designates whether this user can log into the portal/UI."),
    )
    auth0_invitation_id = models.CharField(
        _("Auth0 invitation ID"),
        max_length=255,
        blank=True,
        null=True,
    )
    invitation_sent_at = models.DateTimeField(
        _("Invitation sent at"),
        blank=True,
        null=True,
    )
    invitation_accepted_at = models.DateTimeField(
        _("Invitation accepted at"),
        blank=True,
        null=True,
    )
    invite_status = models.CharField(
        _("Invite status"),
        max_length=20,
        choices=InviteStatus.choices,
        null=True,
        blank=True,
    )
    history = HistoricalRecords(table_name="users_user_changehistory", use_base_model_db=True)

    # Use email as the username field
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    @property
    def idp_user_id(self):
        """Alias for auth0_user_id — the provider subject (Authentik uuid / Auth0 user_id).

        Backed by the same ``auth0_user_id`` column, so it generates no migration.
        Use ``idp_user_id`` in Authentik code paths; use ``idp_reference`` when the
        Authentik integer pk is required.
        """
        return self.auth0_user_id

    @idp_user_id.setter
    def idp_user_id(self, value):
        self.auth0_user_id = value

    def __str__(self):
        """
        Return a string representation of the user.

        Returns:
            str: The user's full name or email.
        """
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.email
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a user is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['email', 'auth0_user_id', 'username']

    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow actions involving this model.
        """
        from apps.users.serializers import UserSerializer
        return UserSerializer    
    
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        from apps.workflows.condition_config import FieldType
        mappings = ModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings()
            mappings.update(nested_mappings)

            # Manually add role field becoz it is not a direct field but a nested one through role assignments
            mappings['role'] = FieldType.DROPDOWN
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        """

        return {}

    @classmethod
    def get_workflow_field_exclusions(cls):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        """
        return []
    
    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.users.serializers import UserSerializer, Auth0UserInviteSerializer
        return Auth0UserInviteSerializer
    
    @classmethod
    def get_bu_field_mappings(cls):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper, BUFieldType, BulkFieldConfig
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls)

        # Yes/No column choosing portal (can log in) vs non-portal (profile only)
        # users — same choice as the invite form's "Enable Application Access"
        # switch. Optional: a blank cell means Yes, so it must not inherit the
        # "null=False → mandatory" inference from get_system_fields().
        app_access = mappings.get('has_app_access')
        if app_access:
            app_access.header_label = "Application Access"
            app_access.is_mandatory = False
            app_access.help_text = (
                "Yes = portal user: can log in (an invite is sent, or a Password "
                "is needed when direct creation is enabled).\n"
                "No = profile only: no login, no invite; any Password is ignored.\n"
                "Blank = Yes."
            )

        # Add the role field mapping manually since it's not a direct field on the model but accessed through role assignments
        # Mandatory (VAMSG-1798): every user enters the system with a role.
        mappings['role'] = BulkFieldConfig(
            field_name='role',
            field_type=BUFieldType.DROPDOWN, 
            dropdown_source="role",
            field_source="name",
            is_mandatory=True,
            )
        
        if hasattr(cls, "get_bu_nested_field_mappings"):
            nested_mappings = cls.get_bu_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings

    @classmethod
    def get_bu_nested_mappings(cls):
        """
        Return a mapping of nested model to bulk update for this model.
        """
        return {}

    @classmethod
    def get_bu_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to bulk update fields for this model.
        This is used to ensure that the correct nested fields are tracked in bulk update operations.
        """

        return {}

    @classmethod
    def get_bu_field_exclusions(cls):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        """
        return ["is_superuser", "is_staff", "is_active", "password", "username", "invite_status"]

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (lookup identity + non-patchable fields)."""
        # has_app_access is creation-time-only (see Auth0UserInviteSerializer).
        return ["email", "is_superuser", "is_staff", "is_active", "password", "username", "invite_status", "has_app_access"]

    def has_role(self, role_identifier):
        """
        Check if the user has a specific role.

        Args:
            role_identifier: The name or ID of the role to check.

        Returns:
            bool: True if the user has the role, False otherwise.
        """
        # If the user is a superuser, they have all roles
        if self.is_superuser:
            return True
            
        # Check if role_identifier is a UUID string (role ID)
        try:
            # Check if the user has a role assignment with this role ID
            return self.role_assignments.filter(
                role__id=role_identifier
            ).exists()
        except (ValueError, TypeError):
            # If role_identifier is not a valid UUID, assume it's a role name
            # Check if the user has a group with the given name
            return self.role_assignments.filter(role__name=role_identifier).exists()
    
    def get_reporting_chain(self, max_levels=8):
        """
        Get the user's reporting chain up to the specified number of levels.
        
        Args:
            max_levels: The maximum number of levels to traverse up the chain.
            
        Returns:
            list: A list of users in the reporting chain, starting with the user's
                 direct manager and going up the hierarchy.
        """
        chain = []
        current_user = self
        
        for _ in range(max_levels):
            if current_user.reporting_manager:
                chain.append(current_user.reporting_manager)
                current_user = current_user.reporting_manager
            else:
                break
        
        return chain
    
    def get_manager_at_level(self, level):
        """
        Get the manager at the specified level in the reporting hierarchy.
        
        Args:
            level: The level in the reporting hierarchy (1-8).
            
        Returns:
            User: The manager at the specified level, or None if not found.
        """
        if level < 1 or level > 8:
            return None
        
        chain = self.get_reporting_chain()
        
        if len(chain) >= level:
            return chain[level - 1]
        
        return None

    def has_permission(self, company_id, action, entity_type):
        """
        Check if the user has a specific permission for a company.
        
        Args:
            company_id: The ID of the company to check permissions for.
            action: The action to check (add, edit, delete, view).
            entity_type: The entity type to check (asset, location, etc.).
            
        Returns:
            bool: True if the user has the permission, False otherwise.
        """
        # Fast path: O(1) frozenset lookup from thread-local permission context.
        # On the first call this request, build the context from the prefetch
        # cache (no extra DB queries); subsequent calls answer instantly.
        from apps.core.context import get_permission_context, set_permission_context, UserPermissionContext
        context_obj = get_permission_context()
        if context_obj is None:
            # Context not yet initialised — build it now from the prefetch cache.
            set_permission_context(self)
            context_obj: UserPermissionContext= get_permission_context()
        
        if context_obj is not None:
            return context_obj.is_owner or (action, entity_type) in context_obj.permissions

        user_roles = self.role_assignments.all()
        
        # Check if any of the roles have the required permission
        for assignment in user_roles:
            role = assignment.role
            if role.has_permission(action, entity_type):
                return True
        
        return False


class Role(models.Model):
    """
    Role model for company-specific user roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("name"), max_length=100)
    description = models.TextField(_("description"), blank=True)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="roles",
        verbose_name=_("Company"),
        help_text=_("The company this role belongs to"),
    )
    is_system_role = models.BooleanField(_("system role"), default=False)
    role_type = models.CharField(
        _("role type"),
        max_length=20,
        choices=[
            ('owner', _('Owner')),
            ('member', _('Member')),
            ('custom', _('Custom')),
        ],
        default='custom'
    )
    is_active = models.BooleanField(_("Active"), default=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_roles",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_roles",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role")
        verbose_name_plural = _("Roles")
        unique_together = [['name', 'company']]
        ordering = ['company', 'name', 'is_active']

    def __str__(self):
        """
        Return a string representation of the role.

        Returns:
            str: The role's name.
        """
        return f"{self.name}"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a role is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    def has_permission(self, action, entity_type):
        """
        Check if this role has a specific permission.
        
        Args:
            action: The action to check (add, edit, delete, view).
            entity_type: The entity type to check (asset, location, etc.).
            
        Returns:
            bool: True if the role has the permission, False otherwise.
        """
        # For system roles with type 'owner', always return True
        # any logic that change in here will be changed in permission context function too
        if self.is_system_role and self.role_type == 'owner':
            return True
        
        # For other roles, check the permissions table
        # return RolePermission.objects.filter(
        #     role=self,
        #     permission__action=action,
        #     permission__entity_type=entity_type
        # ).exists()

        for role_permission in self.permissions.all():
            permission = role_permission.permission
            if permission.action == action and permission.entity_type == entity_type:
                return True

        return False


class UserRoleAssignment(models.Model):
    """
    Model for assigning roles to users within a company.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="role_assignments",
        verbose_name=_("User"),
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="user_assignments",
        verbose_name=_("Role"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_assignments",
        verbose_name=_("created by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Role Assignment")
        verbose_name_plural = _("User Role Assignments")
        unique_together = [['user', 'role']]

    def __str__(self):
        """
        Return a string representation of the role assignment.

        Returns:
            str: The user and role names.
        """
        return f"{self.user} - {self.role}"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.users.serializers import UserRoleAssignmentSerializer
        return UserRoleAssignmentSerializer
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        mappings = ModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        """
        return {}

    @classmethod
    def get_workflow_field_exclusions(cls):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        """
        return []


class Permission(models.Model):
    """
    Model for permissions that can be assigned to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("name"), max_length=100, unique=True)
    description = models.TextField(_("description"), blank=True)
    action = models.CharField(
        _("action"),
        max_length=10,
        choices=[
            ('add', _('Add')),
            ('edit', _('Edit')),
            ('delete', _('Delete')),
            ('view', _('View')),
            ('manage', _('Manage')),
        ]
    )
    entity_type = models.CharField(
        _("entity type"),
        max_length=20,
        choices=[
            ('asset', _('Asset')),
            ('location', _('Location')),
            ('category', _('Category')),
            ('user', _('User')),
            ('manufacturer', _('Manufacturer')),
            ('model', _('Model')),
            ('department', _('Department')),
            ('custom_form', _('Custom Form')),
            ('dashboard', _('Dashboard')),
        ]
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("Permission")
        verbose_name_plural = _("Permissions")
        unique_together = [['action', 'entity_type']]
        ordering = ['entity_type', 'action']

    def __str__(self):
        """
        Return a string representation of the permission.

        Returns:
            str: The permission's name.
        """
        return f"{self.name}"


class RolePermission(models.Model):
    """
    Model for assigning permissions to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="permissions",
        verbose_name=_("Role"),
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name="roles",
        verbose_name=_("Permission"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="role_permissions",
        verbose_name=_("Company"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_permissions",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_role_permissions",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role Permission")
        verbose_name_plural = _("Role Permissions")
        unique_together = [['role', 'permission', 'company']]

    def __str__(self):
        """
        Return a string representation of the role permission.

        Returns:
            str: The role and permission names.
        """
        return f"{self.role} - {self.permission}"


class RoleCategoryAccess(models.Model):
    """
    Model for assigning category access to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="category_access",
        verbose_name=_("Role"),
    )
    category = models.ForeignKey(
        "categories.AssetCategory",
        on_delete=models.CASCADE,
        related_name="role_access",
        verbose_name=_("Category"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="role_category_access",
        verbose_name=_("Company"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_category_access",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_role_category_access",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role Category Access")
        verbose_name_plural = _("Role Category Access")
        unique_together = [['role', 'category', 'company']]

    def __str__(self):
        """
        Return a string representation of the role category access.

        Returns:
            str: The role and category names.
        """
        return f"{self.role} - {self.category}"


class RoleLocationAccess(models.Model):
    """
    Model for assigning location access to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="location_access",
        verbose_name=_("Role"),
    )
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="role_access",
        verbose_name=_("Location"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="role_location_access",
        verbose_name=_("Company"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_location_access",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_role_location_access",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role Location Access")
        verbose_name_plural = _("Role Location Access")
        unique_together = [['role', 'location', 'company']]

    def __str__(self):
        """
        Return a string representation of the role location access.

        Returns:
            str: The role and location names.
        """
        return f"{self.role} - {self.location}"


class RoleStatusVisibility(models.Model):
    """
    Model for assigning asset status visibility to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="status_visibility",
        verbose_name=_("Role"),
    )
    status = models.ForeignKey(
        "master.AssetStatus",
        on_delete=models.CASCADE,
        related_name="role_visibility",
        verbose_name=_("Status"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="role_status_visibility",
        verbose_name=_("Company"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_status_visibility",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_role_status_visibility",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role Status Visibility")
        verbose_name_plural = _("Role Status Visibility")
        unique_together = [['role', 'status', 'company']]

    def __str__(self):
        """
        Return a string representation of the role status visibility.

        Returns:
            str: The role and status names.
        """
        return f"{self.role} - {self.status}"


class RoleDepartmentAccess(models.Model):
    """
    Model for assigning department access to roles.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="department_access",
        verbose_name=_("Role"),
    )
    department = models.ForeignKey(
        "company.Department",
        on_delete=models.CASCADE,
        related_name="role_access",
        verbose_name=_("Department"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="role_department_access",
        verbose_name=_("Company"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_role_department_access",
        verbose_name=_("created by"),
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_role_department_access",
        verbose_name=_("updated by"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Role Department Access")
        verbose_name_plural = _("Role Department Access")
        unique_together = [['role', 'department', 'company']]

    def __str__(self):
        return f"{self.role} - {self.department}"


class UserProfile(models.Model):
    """
    Additional profile information for users.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField("users.User", on_delete=models.CASCADE, related_name="profile", verbose_name=_("User"))
    profile_picture = models.ForeignKey(
        "documents.Document", 
        on_delete=models.SET_NULL,
        related_name="user_profile_pictures",
        verbose_name=_("Profile Picture"),
        blank=True, 
        null=True
    )
    bio = models.TextField(_("bio"), blank=True)
    date_of_birth = models.DateField(_("date of birth"), blank=True, null=True)
    address = models.TextField(_("address"), blank=True)
    language = models.CharField(_("language"), max_length=10, blank=True, default="en")

    objects = CompanyManager()

    def __str__(self):
        """
        Return a string representation of the profile.

        Returns:
            str: The user's name or email.
        """
        return str(self.user)


class NotificationPreference(models.Model):
    """
    User notification preferences.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        "users.User", on_delete=models.CASCADE, related_name="notification_preferences", verbose_name=_("User")
    )
    email_notifications = models.BooleanField(_("email notifications"), default=True)
    push_notifications = models.BooleanField(_("push notifications"), default=True)
    sms_notifications = models.BooleanField(_("SMS notifications"), default=False)

    # Specific notification types
    asset_assignment = models.BooleanField(_("asset assignment"), default=True)
    maintenance_due = models.BooleanField(_("maintenance due"), default=True)
    asset_movement = models.BooleanField(_("asset movement"), default=True)

    def __str__(self):
        """
        Return a string representation of the notification preferences.

        Returns:
            str: The user's name or email.
        """
        return f"Notification preferences for {self.user}"


class DevicePlatform(models.TextChoices):
    """
    Platforms a mobile/web client can register a push-capable device from.
    """
    ANDROID = 'android', _('Android')
    IOS = 'ios', _('iOS')
    WEB = 'web', _('Web')


class DeviceRegistration(models.Model):
    """
    A single registered client device for a user (one user, many devices).

    Deliberately NOT a BaseModel subclass: a device token is a disposable
    control-plane record, not an auditable business record — registration is a
    hard insert and de-registration is a hard delete, so the soft-delete-aware
    CompanyManager and created_by/updated_by audit fields BaseModel provides
    don't apply here.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='device_registrations',
    )
    app_token = models.TextField(
        db_index=True,
        help_text=_("Push/device token supplied by the client; also usable as a WS auth credential."),
    )
    platform = models.CharField(
        max_length=10,
        choices=DevicePlatform.choices,
    )
    device_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text=_("Client-generated stable device identifier (survives app_token rotation)."),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Device Registration')
        verbose_name_plural = _('Device Registrations')
        unique_together = [['user', 'device_id']]

    def __str__(self):
        return f"{self.user.username} - {self.platform} ({self.device_id})"
