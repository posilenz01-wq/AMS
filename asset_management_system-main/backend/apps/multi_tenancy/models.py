import uuid
import copy
from typing import Any
from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth.models import AbstractUser, UserManager, AbstractBaseUser
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.mail import send_mail
from dataclasses import dataclass, asdict
from django.core.exceptions import ValidationError

from apps.multi_tenancy.enums import (
    CloudProvider,
    CloudIdentifierType,
    InfraResources,

    AzureDatabaseResource,
    AWSDatabaseResource,
    GCPDatabaseResource,
    OnPremDatabaseResource,
    AzureStorageResource,
    AWSStorageResource,
    GCPStorageResource,
    OnPremStorageResource,

    ProvisioningStatus,
    ProvisioningStepStatus
)
from apps.core.models import PhoneNumberField


class AdminUser(AbstractBaseUser):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("email address"), unique=True)
    phone_number = PhoneNumberField(_("phone number"), max_length=20, blank=True, null=True)

    username_validator = UnicodeUsernameValidator()
    username = models.CharField(
        _("username"),
        max_length=150,
        unique=True,
        help_text=_(
            "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
        ),
        validators=[username_validator],
        error_messages={
            "unique": _("A user with that username already exists."),
        },
    )
    first_name = models.CharField(_("first name"), max_length=150, blank=True)
    last_name = models.CharField(_("last name"), max_length=150, blank=True)
    is_staff = models.BooleanField(
        _("staff status"),
        default=False,
        help_text=_("Designates whether the user can log into this admin site."),
    )
    is_active = models.BooleanField(
        _("active"),
        default=True,
        help_text=_(
            "Designates whether this user should be treated as active. "
            "Unselect this instead of deleting accounts."
        ),
    )
    date_joined = models.DateTimeField(_("date joined"), default=timezone.now)

    is_superuser = models.BooleanField(
        _("superuser status"),
        default=False,
        help_text=_(
            "Designates that this user has all permissions without "
            "explicitly assigning them."
        ),
    )
    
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

    history = HistoricalRecords(
        table_name="multi_tenancy_adminuser_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True)

    
    objects = UserManager()

    EMAIL_FIELD = "email"
    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        verbose_name = _("Admin User")
        verbose_name_plural = _("Admin Users")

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
    
    def clean(self):
        super().clean()
        self.email = self.__class__.objects.normalize_email(self.email) # type: ignore

    def get_full_name(self):
        """
        Return the first_name plus the last_name, with a space in between.
        """
        full_name = "%s %s" % (self.first_name, self.last_name)
        return full_name.strip()

    def get_short_name(self):
        """Return the short name for the user."""
        return self.first_name

    def email_user(self, subject, message, from_email=None, **kwargs):
        """Send an email to this user."""
        send_mail(subject, message, from_email, [self.email], **kwargs)

    def get_user_permissions(self, obj=None):
        """Dummy: Allow all user permissions."""
        return set()

    def get_group_permissions(self, obj=None):
        """Dummy: Allow all group permissions."""
        return set()

    def get_all_permissions(self, obj=None):
        """Dummy: Allow all permissions."""
        return set()

    def has_perm(self, perm, obj=None):
        """Dummy: Always allow any permission."""
        return True

    def has_perms(self, perm_list, obj=None):
        """Dummy: Always allow all permissions."""
        return True

    def has_module_perms(self, app_label):
        """Dummy: Always allow all module permissions."""
        return True


class AdminUserProfile(models.Model):
    """
    Additional profile information for admin portal users.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(AdminUser, on_delete=models.CASCADE, related_name="profile")
    profile_picture = models.TextField(
        _("profile picture"), 
        blank=True, 
        null=True
    )
    bio = models.TextField(_("bio"), blank=True)
    date_of_birth = models.DateField(_("date of birth"), blank=True, null=True)
    address = models.TextField(_("address"), blank=True)
    language = models.CharField(_("language"), max_length=10, blank=True, default="en")

    def __str__(self):
        """
        Return a string representation of the profile.

        Returns:
            str: The user's name or email.
        """
        return str(self.user)


class ClientOrganization(models.Model):
    """
    Model for client organizations in the multi-tenant system.
    This is the main model for the Catalogue Database that stores all client-org metadata.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True, null=True)

    slug = models.SlugField(
        _("Tenant Slug"),
        max_length=50,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[a-z0-9-]+$',
                message=_("Slug must contain only lowercase letters, numbers, and hyphens.")
            )
        ],
        help_text=_("URL-safe identifier used in resource names and routing")
    )
    
    # Auth0 fields
    organization_id = models.CharField(
        _("Organization ID"),
        max_length=255,
        blank=True,
        null=True,
        help_text=_("Auth0 organization ID"),
        unique=True,
    )
    
    # SSO Related
    sso_enabled = models.BooleanField(_("SSO Enabled"), default=False)
    sso_provider = models.CharField(_("SSO Provider"), max_length=50, blank=True, null=True)
    sso_connection_id = models.CharField(_("SSO Connection ID"), max_length=255, blank=True, null=True)
    sso_settings = models.JSONField(_("SSO Settings"), blank=True, null=True)

    # Provisioning fields
    provisioning_status = models.CharField(
        _("Provisioning Status"),
        max_length=20,
        choices=ProvisioningStatus.choices,
        default=ProvisioningStatus.PENDING,
    )
    provisioning_started_at = models.DateTimeField(_("Provisioning Started At"), blank=True, null=True)
    provisioning_completed_at = models.DateTimeField(_("Provisioning Completed At"), blank=True, null=True)
    
    # Contact information
    contact_name = models.CharField(_("Contact Name"), max_length=100, blank=True, null=True)
    contact_email = models.EmailField(_("Contact Email"), blank=True, null=True)
    contact_phone = models.CharField(_("Contact Phone"), max_length=20, blank=True, null=True)
    
    # Subscription information
    subscription_plan = models.CharField(_("Subscription Plan"), max_length=50, blank=True, null=True)
    subscription_start_date = models.DateField(_("Subscription Start Date"), blank=True, null=True)
    subscription_end_date = models.DateField(_("Subscription End Date"), blank=True, null=True)
    
    # Custom metadata
    custom_metadata = models.JSONField(_("Custom Metadata"), blank=True, null=True)

    # Client Organization Profile
    profile = models.JSONField(
        _("Organization Profile"),
        blank=True,
        null=True,
        default=dict,
    )

    # Lock fields for preventing parallel migrations
    migration_locked = models.BooleanField(
        _("Migration Locked"),
        default=False,
        help_text=_("Indicates if migrations are currently locked for this tenant")
    )
    
    migration_locked_at = models.DateTimeField(
        _("Migration Locked At"),
        blank=True,
        null=True,
        help_text=_("Timestamp when the migration lock was acquired")
    )

    migration_lock_expires_at = models.DateTimeField(
        _("Migration Lock Expires At"),
        blank=True,
        null=True,
        help_text=_("Timestamp when the migration lock will expire")
    )
    
    # Status
    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(
        table_name="multi_tenancy_clientorganization_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="created_client_organizations",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="updated_client_organizations",
        blank=True,
        null=True,
    )

    # Feature flags
    feature_flags = models.JSONField(
        _("Feature Flags"),
        default=dict,
        help_text=_("Dynamic structure for enabling/disabling features per tenant")
    )

    class Meta:
        app_label = 'multi_tenancy'
        verbose_name = _("Client Organization")
        verbose_name_plural = _("Client Organizations")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["organization_id"]),
            models.Index(fields=["provisioning_status"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return str(self.name)
    
    def acquire_migration_lock(self, lock_duration_minutes=30):
        """
        Attempt to acquire a migration lock for this tenant.
        
        Args:
            lock_duration_minutes (int): Duration in minutes before lock expires
            
        Returns:
            bool: True if lock was acquired, False if already locked
        """
        from django.db import transaction
        
        with transaction.atomic():
            # Use select_for_update to prevent race conditions
            org = ClientOrganization.objects.select_for_update().get(pk=self.pk)
            
            now = timezone.now()
            expiration_time = now + timezone.timedelta(minutes=lock_duration_minutes)
            
            # Check if lock is available (not locked or expired)
            if org.migration_locked:
                # Check if lock has expired
                if org.migration_lock_expires_at and org.migration_lock_expires_at < now:
                    # Stale lock - can acquire
                    pass
                else:
                    # Valid lock exists
                    return False
            
            # Acquire the lock
            org.migration_locked = True
            org.migration_locked_at = now
            org.migration_lock_expires_at = expiration_time
            org.save(update_fields=[
                'migration_locked',
                'migration_locked_at',
                'migration_lock_expires_at',
                'updated_at'
            ])
            
            # Refresh from DB to get updated values
            return True

    def release_migration_lock(self):
        """
        Release the migration lock for this tenant.
        
        Args:
            success (bool): Whether the migration completed successfully
            error_message (str): Error message if migration failed
            error_traceback (str): Error traceback if migration failed
        """
        from django.db import transaction
        
        with transaction.atomic():
            org = ClientOrganization.objects.select_for_update().get(pk=self.pk)
            
            # Release lock
            org.migration_locked = False
            org.migration_locked_at = None
            org.migration_lock_expires_at = None
            
            org.save()
            
    def is_migration_locked(self):
        """
        Check if migration is currently locked (considering expiration).
        
        Returns:
            bool: True if locked and not expired, False otherwise
        """
        if not self.migration_locked:
            return False
        
        # Check if lock has expired
        if self.migration_lock_expires_at:
            now = timezone.now()
            if self.migration_lock_expires_at < now:
                return False  # Lock expired
        
        return True
    
    def can_run_migration(self):
        """
        Check if migration can be run for this tenant.
        
        Returns:
            tuple: (can_run: bool, reason: str)
        """
        if not self.is_active:
            return False, "Tenant is not active"
        
        return True, "Can run migration"
    
    @classmethod
    def get_stale_locks(cls, stale_threshold_minutes=60):
        """
        Get all tenants with stale migration locks.
        
        Args:
            stale_threshold_minutes (int): Minutes after which a lock is considered stale
            
        Returns:
            QuerySet: ClientOrganization objects with stale locks
        """
        from django.db.models import Q
        
        now = timezone.now()
        stale_time = now - timezone.timedelta(minutes=stale_threshold_minutes)
        
        return cls.objects.filter(
            Q(migration_locked=True) &
            (
                Q(migration_lock_expires_at__lt=now) |  # Expired locks
                Q(migration_locked_at__lt=stale_time)    # Old locks without expiration
            )
        )
    
    @classmethod
    def cleanup_stale_locks(cls, stale_threshold_minutes=60):
        """
        Clean up all stale migration locks.
        
        Args:
            stale_threshold_minutes (int): Minutes after which a lock is considered stale
            
        Returns:
            int: Number of locks cleaned up
        """
        from django.db import transaction
        
        stale_locks = cls.get_stale_locks(stale_threshold_minutes)
        count = 0
        
        for org in stale_locks:
            with transaction.atomic():
                locked_org = cls.objects.select_for_update().get(pk=org.pk)
                locked_org.migration_locked = False
                locked_org.migration_locked_at = None
                locked_org.migration_lock_expires_at = None
                locked_org.save()
                count += 1

        return count

    def set_profile_field(self, field_name: str, value: Any) -> None:
        """
        Safely set or update a field in the organization profile JSON.
        
        Args:
            field_name: The profile field key
            value: The value to set
        """
        if self.profile is None:
            self.profile = {}
        
        self.profile[field_name] = value
        # Trigger JSONField change detection
        self.profile = dict(self.profile)

    def get_profile_field(self, field_name: str, default: Any = None) -> Any:
        """
        Get a specific field from the organization profile.
        
        Args:
            field_name: The profile field key
            default: Default value if not found
        Returns:
            The field value or default
        """

        if not self.profile:
            return default
        
        return self.profile.get(field_name, default)
    
    def delete_profile_field(self, field_name: str) -> bool:
        """
        Delete a specific field from the organization profile.
        
        Args:
            field_name: The profile field key
        Returns:

            bool: True if deleted, False if not found
        """

        if not self.profile or field_name not in self.profile:
            return False

        del self.profile[field_name]

        # Trigger JSONField change detection
        self.profile = dict(self.profile)
        return True

    def set_custom_metadata_field(self, field_name: str, value: Any) -> None:
        """
        Safely set or update a field in the custom metadata JSON.
        
        Args:
            field_name: The metadata field key
            value: The value to set
        """
        if self.custom_metadata is None:
            self.custom_metadata = {}
        
        self.custom_metadata[field_name] = value
        # Trigger JSONField change detection
        self.custom_metadata = dict(self.custom_metadata)

    def get_custom_metadata_field(self, field_name: str, default: Any = None) -> Any:
        """
        Get a specific field from the custom metadata.
        
        Args:
            field_name: The metadata field key
            default: Default value if not found
        Returns:

            The field value or default
        """

        if not self.custom_metadata:
            return default
        
        return self.custom_metadata.get(field_name, default)

    def delete_custom_metadata_field(self, field_name: str) -> bool:
        """
        Delete a specific field from the custom metadata.
        
        Args:
            field_name: The metadata field key
        Returns:
            bool: True if deleted, False if not found
        """
        if not self.custom_metadata or field_name not in self.custom_metadata:
            return False
        
        del self.custom_metadata[field_name]
        # Trigger JSONField change detection
        self.custom_metadata = dict(self.custom_metadata)
        return True

# -------------------------------------------------------------------
# 1. InfraProvider (Merged: Provider + Resource Configuration)
# -------------------------------------------------------------------
class InfraProvider(models.Model):
    """
    Represents a cloud or infrastructure provider and holds all
    resource configuration (Postgres, KeyVault, Storage, etc.)
    as flexible JSON structures.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_organization = models.OneToOneField(
        ClientOrganization,
        on_delete=models.CASCADE,
        related_name="infra_provider",
    )
    provider = models.CharField(max_length=50, choices=CloudProvider.choices, default=CloudProvider.AZURE)
    display_name = models.CharField(max_length=100)
    region = models.CharField(max_length=50, blank=True, null=True)
    identifier = models.CharField(max_length=255, help_text="Unique identifier for the provider cloud account or setup.")
    identifier_type = models.CharField(max_length=50, choices=CloudIdentifierType.choices, default=CloudIdentifierType.RESOURCE_GROUP)

    is_active = models.BooleanField(default=True)

    # Holds resource definitions, credentials, endpoints, etc.
    resources = models.JSONField(
        _("Resources and Endpoints"),
        blank=True,
        null=True,
        help_text=_(
            "Dynamic structure for storing resource data per provider. "
            "Example: {'postgres': {...}, 'keyvault': {...}, 'storage': {...}}"
        ),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(
        table_name="multi_tenancy_infraprovider_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True
    )

    class Meta:
        app_label = "multi_tenancy"
        verbose_name = _("Infra Provider")
        verbose_name_plural = _("Infra Providers")
        ordering = ["display_name"]
        # unique_together = [("client_organization", "provider")]
        unique_together = [("client_organization", "identifier")]

    def __str__(self):
        return self.display_name
    
    def save(self, *args, **kwargs):
        """
        Override save to:
        1. Ensure you can't update or set null to the provider, region if identifier exists
        2. Prevent updates to immutable fields (provider, region) if identifier exists
        3. Ensure data integrity
        """

        # --- 1. Protect immutable fields if identifier exists ---
        if self.pk:
            try:
                # Existing instance - fetch from DB
                old_instance = InfraProvider.objects.get(pk=self.pk)
                if old_instance.identifier:
                    if old_instance.provider != self.provider:
                        raise ValidationError({
                                'provider': 'Provider cannot be changed after creation. '
                                        f'Current: {old_instance.provider}, Attempted: {self.provider}'
                            })
                    if old_instance.region != self.region:
                        raise ValidationError({
                                'region': 'Region cannot be changed once identifier is set. '
                                        f'Current: {old_instance.region}, Attempted: {self.region}'
                            })
                    # Prevent setting provider to null
                    if not self.provider:
                        raise ValidationError({
                            'provider': 'Provider cannot be set to null once identifier exists.'
                        })
                    
                    # Prevent setting region to null
                    if not self.region:
                        raise ValidationError({
                            'region': 'Region cannot be set to null once identifier exists.'
                        })
            except InfraProvider.DoesNotExist:
                pass  # New instance, no checks needed

        # --- 2. If identifier is being set, ensure provider and region are not null ---
        if self.identifier:
            if not self.provider:
                raise ValidationError({
                    'provider': 'Provider cannot be null when identifier is set.'
                })
            
            if not self.region:
                raise ValidationError({
                    'region': 'Region cannot be null when identifier is set.'
                })  
            
        super().save(*args, **kwargs)
    
    # --- Resource fetchers ---
    def get_database(self) -> AzureDatabaseResource | AWSDatabaseResource | GCPDatabaseResource | OnPremDatabaseResource | None:
        """
        Returns the postgres resource as the correct dataclass instance based on provider.
        """
        data = (self.resources or {}).get("database")
        if not data:
            return None

        if self.provider == CloudProvider.AZURE:
            return AzureDatabaseResource(**data)
        elif self.provider == CloudProvider.AWS:
            return AWSDatabaseResource(**data)
        elif self.provider == CloudProvider.GCP:
            return GCPDatabaseResource(**data)
        elif self.provider == CloudProvider.ONPREM:
            return OnPremDatabaseResource(**data)
        return None

    def get_storage(self) -> AzureStorageResource | AWSStorageResource | GCPStorageResource | OnPremStorageResource | None:
        """
        Returns the storage resource as the correct dataclass instance based on provider.
        """
        data = (self.resources or {}).get("storage")
        if not data:
            return None

        if self.provider == CloudProvider.AZURE:
            return AzureStorageResource(**data)
        elif self.provider == CloudProvider.AWS:
            return AWSStorageResource(**data)
        elif self.provider == CloudProvider.GCP:
            return GCPStorageResource(**data)
        elif self.provider == CloudProvider.ONPREM:
            return OnPremStorageResource(**data)
        return None
    
    def get_resource(self, resource_name: str):
        """
        Generic getter: Returns the resource dict for the given name.
        """
        return (self.resources or {}).get(resource_name)
    
    def set_resource(self, resource_name: str, resource_data: dict, merge: bool = True) -> None:
        """
        Safely set or update a resource in the resources JSON field.
        
        Args:
            resource_name: The resource key (e.g., 'database', 'storage', 'keyvault')
            resource_data: The resource configuration dict
            merge: If True, merge with existing data. If False, replace completely.
        
        Example:
            infra_provider.set_resource('database', {
                'compute_sku': 'Standard_DS1_v2',
                'backup_retention_days': 7
            })
        """
        if self.resources is None:
            self.resources = {}
        
        if merge and resource_name in self.resources:
            # Deep merge: preserve existing keys, update/add new ones
            existing = self.resources.get(resource_name, {})
            if isinstance(existing, dict) and isinstance(resource_data, dict):
                merged = self._deep_merge(existing, resource_data)
                self.resources[resource_name] = merged
            else:
                # If not both dicts, replace
                self.resources[resource_name] = resource_data
        else:
            # Replace mode or new resource
            self.resources[resource_name] = resource_data
    
    def update_resource_field(self, resource_name: str, field_path: str, value: Any) -> bool:
        """
        Update a specific field within a resource using dot notation.
        
        Args:
            resource_name: The resource key (e.g., 'database', 'storage')
            field_path: Dot-separated path within the resource (e.g., 'backup.retention_days')
            value: The new value to set
        
        Returns:
            True if successful, False otherwise
        
        Example:
            infra_provider.update_resource_field(
                'database', 
                'backup_retention_days', 
                14
            )
        """
        if self.resources is None:
            self.resources = {}
        
        if resource_name not in self.resources:
            self.resources[resource_name] = {}
        
        resource = self.resources[resource_name]
        if not isinstance(resource, dict):
            return False
        
        # Navigate using dot notation
        keys = field_path.split('.')
        current = resource
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            if not isinstance(current[key], dict):
                return False
            current = current[key]
        
        # Set the final value
        current[keys[-1]] = value
        
        # Trigger JSONField change detection
        self.resources = dict(self.resources)
        return True
    
    def delete_resource_field(self, resource_name: str, field_path: str) -> bool:
        """
        Delete a specific field from a resource.
        
        Args:
            resource_name: The resource key
            field_path: Dot-separated path to the field to delete
        
        Returns:
            True if deleted, False if not found
        
        Example:
            infra_provider.delete_resource_field('database', 'geo_redundant_backup')
        """
        if not self.resources or resource_name not in self.resources:
            return False
        
        resource = self.resources[resource_name]
        if not isinstance(resource, dict):
            return False
        
        keys = field_path.split('.')
        current = resource
        
        # Navigate to parent
        for key in keys[:-1]:
            if not isinstance(current, dict) or key not in current:
                return False
            current = current[key]
        
        # Delete the final key
        final_key = keys[-1]
        if isinstance(current, dict) and final_key in current:
            del current[final_key]
            # Trigger JSONField change detection
            self.resources = dict(self.resources)
            return True
        
        return False
    
    def get_resource_field(self, resource_name: str, field_path: str, default: Any = None) -> Any:
        """
        Get a specific field from a resource using dot notation.
        
        Args:
            resource_name: The resource key
            field_path: Dot-separated path to the field
            default: Default value if not found
        
        Returns:
            The field value or default
        
        Example:
            retention = infra_provider.get_resource_field(
                'database', 
                'backup_retention_days', 
                default=7
            )
        """
        if not self.resources or resource_name not in self.resources:
            return default
        
        resource = self.resources[resource_name]
        if not isinstance(resource, dict):
            return default
        
        keys = field_path.split('.')
        current = resource
        
        for key in keys:
            if not isinstance(current, dict) or key not in current:
                return default
            current = current[key]
        
        return current
    
    def _deep_merge(self, base: dict, updates: dict) -> dict:
        """
        Deep merge two dictionaries. Updates take precedence.
        
        Args:
            base: The base dictionary
            updates: Dictionary with updates
        
        Returns:
            Merged dictionary
        """
        result = copy.deepcopy(base)
        
        for key, value in updates.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                # Recursive merge for nested dicts
                result[key] = self._deep_merge(result[key], value)
            else:
                # Replace or add
                result[key] = copy.deepcopy(value)
        
        return result
    
    # --- Typed Resource Setters ---

    def set_database(self, database_config: dict, merge: bool = True) -> None:
        """Set or update Database resource configuration."""
        self.set_resource('database', database_config, merge=merge)

    def set_storage(self, storage_config: dict, merge: bool = True) -> None:
        """Set or update Storage resource configuration."""
        self.set_resource('storage', storage_config, merge=merge)

    @property
    def form_builder_schema(self) -> dict:
        """
        Returns the provider and resources in the schema expected by the infra-builder.
        """

        from apps.multi_tenancy.service import InfraProviderService

        # Azure + on-prem implemented; AWS/GCP fall through to {} (not yet supported).
        # Pass self so per-field `editable` reflects this org's provisioned/enabled state.
        return InfraProviderService.form_builder_schema_for(self.provider, infra_provider=self)


class ConnectionConfiguration(models.Model):
    """
    Model for storing secure connection configurations for client organizations.
    Stores connection details as Key Vault URIs rather than plain text.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_organization = models.OneToOneField(
        ClientOrganization,
        on_delete=models.CASCADE,
        related_name="connection_configuration",
    )
    
    # Database connection details (stored as Key Vault URIs)
    database_key_vault_uri = models.TextField(
        _("Database Key Vault URI"),
        help_text=_("URI to the database connection string in Key Vault"),
        blank=True,
        null=True,
    )
    
    # Storage connection details (stored as Key Vault URIs)
    storage_key_vault_uri = models.TextField(
        _("Storage Key Vault URI"),
        help_text=_("URI to the storage connection string in Key Vault"),
        blank=True,
        null=True,
    )
    
    # Additional connection details
    connection_details = models.JSONField(
        _("Connection Details"),
        blank=True,
        null=True,
        help_text=_("Additional connection details (non-sensitive)"),
    )
    
    # Status
    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(
        table_name="multi_tenancy_connectionconfiguration_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="created_connection_configurations",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="updated_connection_configurations",
        blank=True,
        null=True,
    )

    class Meta:
        app_label = 'multi_tenancy'
        verbose_name = _("Connection Configuration")
        verbose_name_plural = _("Connection Configurations")
        ordering = ["client_organization__name"]
        indexes = [
            models.Index(fields=["client_organization"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"Connection Configuration for {self.client_organization.name}"


class ProvisioningStep(models.Model):
    """
    Model for tracking individual provisioning steps for client organizations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_organization = models.ForeignKey(
        ClientOrganization,
        on_delete=models.CASCADE,
        related_name="provisioning_steps",
    )
    
    # Step details
    step_name = models.CharField(_("Step Name"), max_length=100)
    step_description = models.TextField(_("Step Description"), blank=True, null=True)
    
    # Status
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=ProvisioningStepStatus.choices,
        default=ProvisioningStepStatus.PENDING,
    )

    # Sub-steps (JSON field for flexible structure)
    sub_steps = models.JSONField(
        _("Sub Steps"),
        blank=True,
        default=list,
        help_text=_("Track sub-steps as JSON.")
    )
    
    # Error details
    error_message = models.TextField(_("Error Message"), blank=True, null=True)
    retry_count = models.PositiveIntegerField(_("Retry Count"), default=0)
    
    # Timestamps
    started_at = models.DateTimeField(_("Started At"), blank=True, null=True)
    completed_at = models.DateTimeField(_("Completed At"), blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    # Audit
    executed_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="executed_provisioning_steps",
        blank=True,
        null=True,
    )

    history = HistoricalRecords(
        table_name="multi_tenancy_provisioningstep_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True)

    class Meta:
        app_label = 'multi_tenancy'
        verbose_name = _("Provisioning Step")
        verbose_name_plural = _("Provisioning Steps")
        ordering = ["client_organization__name"]
        unique_together = [["client_organization", "step_name"]]
        indexes = [
            models.Index(fields=["client_organization"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.step_name} for {self.client_organization.name}"
    
    def time_taken(self):
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    @property
    def dependencies(self) -> list['ProvisioningStep']:
        """
        Get list of ProvisioningStep instances that this step depends on.
       
        Returns:
            list[ProvisioningStep]: List of dependent step instances for the same client organization
            
        Raises:
            ProvisioningStep.DoesNotExist: If any dependency step is missing in the database
        """
        from apps.multi_tenancy.enums import PROVISIONING_STEPS
        
        # Find the configuration for this step
        dependency_names = []
        for step_config in PROVISIONING_STEPS:
            if step_config['name'] == self.step_name:
                dependency_names = step_config['dependencies']
                break
        
        if not dependency_names:
            return []
        
        # Fetch all dependency instances
        dependency_steps = list(
            ProvisioningStep.objects.filter(
                client_organization=self.client_organization,
                step_name__in=dependency_names
            )
        )
        
        # Check if all dependencies exist in DB
        found_names = {step.step_name for step in dependency_steps}
        missing_names = set(dependency_names) - found_names
        
        if missing_names:
            raise ProvisioningStep.DoesNotExist(
                f"Missing dependency steps for '{self.step_name}' in organization "
                f"'{self.client_organization.name}': {', '.join(missing_names)}"
            )
        
        # Return in the order defined in PROVISIONING_STEPS (dependency list order)
        ordered_steps = []
        for dep_name in dependency_names:
            for step in dependency_steps:
                if step.step_name == dep_name:
                    ordered_steps.append(step)
                    break
        
        return ordered_steps
   
    @property
    def next_dependencies(self) -> list['ProvisioningStep']:
        """
        Get list of ProvisioningStep instances that depend on this step (next steps in chain).
       
        Returns:
            list[ProvisioningStep]: List of next step instances that have this step as a dependency
            
        Raises:
            ProvisioningStep.DoesNotExist: If any next step that should exist is missing in the database
        """
        from apps.multi_tenancy.enums import PROVISIONING_STEPS
        
        # Find all steps that have this step as a dependency
        next_step_names = []
        for step_config in PROVISIONING_STEPS:
            if self.step_name in step_config['dependencies']:
                next_step_names.append(step_config['name'])
        
        if not next_step_names:
            return []
        
        # Fetch all next step instances
        next_steps = list(
            ProvisioningStep.objects.filter(
                client_organization=self.client_organization,
                step_name__in=next_step_names
            )
        )
        
        # Check if all next steps exist in DB
        found_names = {step.step_name for step in next_steps}
        missing_names = set(next_step_names) - found_names
        
        if missing_names:
            raise ProvisioningStep.DoesNotExist(
                f"Missing next steps that depend on '{self.step_name}' in organization "
                f"'{self.client_organization.name}': {', '.join(missing_names)}"
            )
        
        # Return in the order defined in PROVISIONING_STEPS (list index order)
        step_order_map = {step_config['name']: idx for idx, step_config in enumerate(PROVISIONING_STEPS)}
        next_steps.sort(key=lambda s: step_order_map.get(s.step_name, float('inf')))
        
        return next_steps

    def retry(self, executed_by=None):
        """
        Reset a failed step to pending state for retry.
        
        Args:
            executed_by: AdminUser who initiated the retry
            
        Raises:
            ValueError: If step is not in FAILED state
        """
        if self.status != ProvisioningStepStatus.FAILED:
            raise ValueError(f"Cannot retry step in {self.status} state. Only FAILED steps can be retried.")
        
        self.status = ProvisioningStepStatus.PENDING
        self.error_message = None
        self.started_at = None
        self.completed_at = None
        self.retry_count += 1
        self.executed_by = executed_by
        self.save(update_fields=[
            'status', 'error_message', 'started_at', 'completed_at', 
            'retry_count', 'executed_by', 'updated_at'
        ])


    def can_retry(self) -> bool:
        """Check if this step can be retried."""
        return self.status == ProvisioningStepStatus.FAILED


class ClientAdminUser(models.Model):
    """
    Model for storing client organization admin user details.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_organization = models.OneToOneField(  # Changed to OneToOneField
        ClientOrganization,
        on_delete=models.CASCADE,
        related_name="admin_user",  # organization has one admin user
    )
    
    # User details
    user = models.ForeignKey(
        AdminUser,
        on_delete=models.CASCADE,
        related_name="client_admins",   # A user can be admin for multiple client orgs
    )
    
    # Status
    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(
        table_name="multi_tenancy_clientadminuser_history",
        user_model="multi_tenancy.AdminUser",
        use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="created_client_admin_users",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="updated_client_admin_users",
        blank=True,
        null=True,
    )

    class Meta:
        app_label = 'multi_tenancy'
        verbose_name = _("Client Admin User")
        verbose_name_plural = _("Client Admin Users")
        ordering = ["client_organization__name", "user__email"]
        unique_together = [["client_organization", "user"]]
        indexes = [
            models.Index(fields=["client_organization"]),
            models.Index(fields=["user"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.user.email} for {self.client_organization.name}"


class AuditLog(models.Model):
    """
    Model for storing audit logs of administrative actions.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_organization = models.ForeignKey(
        ClientOrganization,
        on_delete=models.CASCADE,
        related_name="audit_logs",
        blank=True,
        null=True,
    )
    
    # Action details
    action = models.CharField(_("Action"), max_length=100)
    action_type = models.CharField(_("Action Type"), max_length=50)
    resource_type = models.CharField(_("Resource Type"), max_length=100)
    resource_id = models.CharField(_("Resource ID"), max_length=255, blank=True, null=True)

    message = models.TextField(_("Message"), blank=True, null=True)
    
    # Details
    details = models.JSONField(_("Details"), blank=True, null=True) # args, kwargs 
    
    # User information
    user = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        blank=True,
        null=True,
    )
    user_email = models.EmailField(_("User Email"), blank=True, null=True)
    ip_address = models.GenericIPAddressField(_("IP Address"), blank=True, null=True)
    
    # Timestamps
    timestamp = models.DateTimeField(_("Timestamp"), auto_now_add=True)

    class Meta:
        app_label = 'multi_tenancy'
        verbose_name = _("Audit Log")
        verbose_name_plural = _("Audit Logs")
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["client_organization"]),
            models.Index(fields=["action_type"]),
            models.Index(fields=["resource_type"]),
            models.Index(fields=["user"]),
            models.Index(fields=["timestamp"]),
        ]

    def __str__(self):
        return f"{self.action} by {self.user_email or 'Unknown'} at {self.timestamp}"


class GlobalConfig(models.Model):
    """
    Generic key-value configuration store for admin-level (catalogue DB) settings.
    Keys use dot-notation prefixes, e.g. "email.smtp.host", "email.active_provider".
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(_("Key"), max_length=255, unique=True)
    value = models.JSONField(_("Value"), null=True)
    description = models.TextField(_("Description"), blank=True, default="")
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    class Meta:
        app_label = "multi_tenancy"
        verbose_name = _("Global Config")
        verbose_name_plural = _("Global Configs")
        ordering = ["key"]
        indexes = [
            models.Index(fields=["key"]),
        ]

    def __str__(self):
        return f"{self.key} = {self.value[:50]}"