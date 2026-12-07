from rest_framework import serializers
from rest_framework import serializers
import re
import logging

from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.multi_tenancy.tenant_context import tenant_context

from apps.multi_tenancy.enums import ProvisioningStatus
from apps.multi_tenancy.models import (
    ClientOrganization,
    ConnectionConfiguration,
    ProvisioningStep,
    ClientAdminUser,
    AuditLog,
    AdminUser,
    AdminUserProfile,
    InfraProvider
)

from apps.multi_tenancy.services.tenant import TenantService

logger = logging.getLogger(__name__)

class AdminUserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for the AdminUserProfile model.
    """

    class Meta:
        model = AdminUserProfile
        fields = "__all__"
        read_only_fields = [
            "id", 
            "user"
            ]

class AdminUserBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    class Meta:
        model = AdminUser
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'is_superuser',
            'is_staff',
            'auth0_user_id',
        ]

class AdminUserSerializer(serializers.ModelSerializer):

    additional_info = AdminUserProfileSerializer(source="profile")

    phone_number_detail = serializers.JSONField(source="get_phone_number_data", read_only=True)

    class Meta:
        model = AdminUser
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'phone_number_detail',
            'is_active',
            'is_superuser',
            'is_staff',
            'auth0_user_id',
            'additional_info'
        ]

        read_only_fields = [
            'id',
            'username',
            'email',
            ]

    def validate_email(self, value):

        # implement the email validation logic
        return value

    def validate_username(self, value):
        
        if value is None:
            raise serializers.ValidationError("Username cannot be null.")

        return value

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)  # data from 'additional_info'

        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Handle UserProfile creation or update
        if profile_data is not None:
            profile, created = AdminUserProfile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance
        

class ClientOrganizationBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Basic Info Serializer for ClientOrganization model.
    """

    class Meta:
        model = ClientOrganization
        fields = [
            'id', 
            'name', 
            'description', 
            'slug',
            'organization_id', 
            'provisioning_status',
            'provisioning_started_at', 
            'provisioning_completed_at', 
            'contact_name',
            'contact_email', 
            'contact_phone', 
            'is_active', 
            'created_at', 
            'created_by',
            'updated_at',
            'updated_by'
        ]
        read_only_fields = [
            'id', 
            'created_at', 
            'updated_at'
            ]


class ClientOrganizationSerializer(serializers.ModelSerializer):
    """
    Serializer for ClientOrganization model.
    """

    user_count = serializers.SerializerMethodField(read_only=True)
    created_by_detail = AdminUserBasicInfoSerializer(source="created_by",read_only=True)
    updated_by_detail = AdminUserBasicInfoSerializer(source="updated_by",read_only=True)

    class Meta:
        model = ClientOrganization
        fields = [
            'id', 
            'name', 
            'description', 
            'slug',
            'organization_id', 
            'sso_enabled',
            'sso_provider',
            'sso_connection_id',
            'sso_settings',
            'provisioning_status',
            'provisioning_started_at', 
            'provisioning_completed_at', 
            'contact_name',
            'contact_email', 
            'contact_phone', 
            'subscription_plan',
            'subscription_start_date', 
            'subscription_end_date', 
            'custom_metadata',
            'feature_flags',
            'is_active',
            'created_at',
            'created_by_detail',
            'updated_at',
            'updated_by_detail',
            'user_count'
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at'
            ]

    def validate(self, attrs):
        if self.instance is not None and attrs.get('is_active') is True and self.instance.is_active is False:
            if self.instance.provisioning_status != ProvisioningStatus.COMPLETED:
                raise serializers.ValidationError({
                    'is_active': 'Organization cannot be enabled until provisioning is completed.'
                })
        return attrs

    def get_user_count(self, obj):
        """ 
        This method will fetch the list of users for this organization from the Tenant Table
        """
        
        user_count = TenantService.get_user_count(obj)

        return user_count if user_count else None


class InfraProviderSerializer(serializers.ModelSerializer):
    """
    Serializer for InfraProvider model.
    """
    
    form_builder_schema = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = InfraProvider
        fields = [
            'id', 
            'provider', 
            'display_name', 
            'region', 
            'identifier',
            'identifier_type',
            'is_active',
            'resources',
            'created_at',
            'updated_at',
            'form_builder_schema'
        ]
        read_only_fields = [
            'id', 
            'client_organization', 
            'created_at',
            'updated_at'
            ]

    def get_form_builder_schema(self, obj):
        """
        This method will fetch the form builder schema based on the infra provider
        """
        
        return obj.form_builder_schema if obj else {}



class ConnectionConfigurationSerializer(serializers.ModelSerializer):
    """
    Serializer for ConnectionConfiguration model.
    """

    class Meta:
        model = ConnectionConfiguration
        fields = [
            'id', 
            'client_organization', 
            'database_key_vault_uri', 
            'storage_key_vault_uri',
            'connection_details', 
            'is_active', 
            'created_at', 
            'updated_at'
        ]
        read_only_fields = [
            'id', 
            'client_organization',
            'created_at', 
            'updated_at'
            ]
        

class ClientOrganizationDetailedSerializer(serializers.ModelSerializer):

    user_count = serializers.SerializerMethodField(read_only=True)
    created_by_detail = AdminUserBasicInfoSerializer(source="created_by",read_only=True)
    updated_by_detail = AdminUserBasicInfoSerializer(source="updated_by",read_only=True)
    admin_user_detail = serializers.SerializerMethodField(read_only=True)
    infra_provider= InfraProviderSerializer( read_only=True)
    is_migration_locked = serializers.SerializerMethodField(read_only=True)
    profile = serializers.SerializerMethodField(read_only=True)
    feature_flags_schema = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ClientOrganization
        fields = [
            'id',
            'name',
            'description',
            'slug',
            'organization_id',
            'sso_enabled',
            'sso_provider',
            'sso_connection_id',
            'sso_settings',
            'provisioning_status',
            'provisioning_started_at',
            'provisioning_completed_at',
            'contact_name',
            'contact_email',
            'contact_phone',
            'subscription_plan',
            'subscription_start_date',
            'subscription_end_date',
            'custom_metadata',
            'feature_flags',
            'feature_flags_schema',
            'is_active',
            'created_at',
            'created_by_detail',
            'updated_at',
            'updated_by_detail',
            'admin_user_detail',
            'user_count',
            'infra_provider',
            'migration_locked',
            'migration_locked_at',
            'migration_lock_expires_at',
            'is_migration_locked',
            'profile'
        ]
        read_only_fields = [
            'id', 
            'created_at', 
            'updated_at'
            ]
        
    def get_user_count(self, obj):
        """ 
        This method will fetch the list of users for this organization from the Tenant Table
        """
        
        user_count = TenantService.get_user_count(obj)

        return user_count if user_count else None
    
    def get_is_migration_locked(self, obj):
        """
        This method will return if the migration is locked for this organization
        """
        return obj.is_migration_locked()

    def get_feature_flags_schema(self, obj):
        """
        This method will fetch the feature-flags form schema for this organization's
        infra provider (EDIT flow — fields locked per FeatureFlagService are stamped
        non-editable, e.g. on-prem's user_creation_mode).
        """
        from apps.multi_tenancy.service import FeatureFlagService

        infra_provider = getattr(obj, 'infra_provider', None)
        if not infra_provider:
            return {}

        return FeatureFlagService.feature_flags_schema_for(infra_provider.provider, client_org=obj)

    def get_admin_user_detail(self, obj):
        """
        Returns the organization's own admin (ClientAdminUser.user), not the
        staff/superadmin who submitted the org-creation form (created_by).
        """
        admin_rel = getattr(obj, 'admin_user', None)
        return AdminUserSerializer(admin_rel.user).data if admin_rel else None

    def get_profile(self, obj):
        """
        This method will return the profile for this organization
        """

        profile = obj.profile or {}

        if not profile:
            return {}

        #  get the detailed document object if logo available
        logo = profile.get("logo", None)
        if logo:

            try:
                with tenant_context(obj.id):
                    
                    from apps.documents.models import Document
                    from apps.documents.serializers import DocumentSerializer
                    from apps.multi_tenancy.service import setup_tenant_database

                    # Setup Tenant DB Connection
                    setup_tenant_database(obj)

                    document = Document.objects.get(id=logo)
                    
                    logo_detail = dict(DocumentSerializer(document).data)
                    logo_detail['download_sas_url'] = document.get_download_url(expire_seconds=1209600)
                    profile['logo_detail'] = logo_detail
                    
            except Exception as e:
                logger.error(f"Error fetching logo document for organization {obj.id}: {str(e)}")
                profile['logo_detail'] = None
                profile['logo'] = None

        return profile if profile else {}


class ClientOrganizationCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new ClientOrganization.
    """
    class Meta:
        model = ClientOrganization
        fields = [
            'id', 
            'name', 
            'description', 
            'contact_name', 
            'contact_email',
            'contact_phone', 
            'subscription_plan', 
            'subscription_start_date',
            'subscription_end_date', 
            'custom_metadata', 
            'is_active',
        ]
        read_only_fields = ['id']


class ProvisioningStepSerializer(serializers.ModelSerializer):
    """
    Serializer for ProvisioningStep model.
    """
    class Meta:
        model = ProvisioningStep
        fields = [
            'id', 
            'client_organization', 
            'step_name',
            'step_description', 
            'status', 
            'error_message',
            'retry_count', 
            'started_at', 
            'completed_at', 
            'created_at', 
            'updated_at',
        ]
        read_only_fields = [
            'id', 
            'created_at', 
            'updated_at'
            ]


class ProvisioningStepUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating a ProvisioningStep.
    """
    class Meta:
        model = ProvisioningStep
        fields = [
            'status', 
            'error_message', 
            'retry_count', 
            'started_at', 
            'completed_at'
            ]


class ClientAdminUserSerializer(serializers.ModelSerializer):
    """
    Serializer for ClientAdminUser model.
    """
    client_organization_detail = ClientOrganizationSerializer(source='client_organization', read_only=True)
    user_detail = AdminUserSerializer(source='user', read_only=True)
    
    class Meta:
        model = ClientAdminUser
        fields = [
            'id', 
            'client_organization', 
            'client_organization_detail',
            'user',
            'user_detail',
            'is_active', 
            'created_at', 
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AuditLogSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for AuditLog model.
    """
   
    details_string = serializers.SerializerMethodField(read_only=True)
    user_details = AdminUserBasicInfoSerializer(source='user', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id', 
            'client_organization', 
            'action',
            'action_type', 
            'resource_type', 
            'resource_id',
            'message', 
            'details',
            'details_string',
            'user',
            'user_details',
            'user_email', 
            'ip_address', 
            'timestamp',
        ]
        read_only_fields = ['id', 'timestamp']

    def get_details_string(self, obj):
        """
        Convert the details JSON field to a string representation.
        """
        if obj.details:
            return str(obj.details)
        return None


class ClientOrganizationDashboardSerializer(serializers.ModelSerializer):
    """
    Serializer for the client organization dashboard.
    Includes additional information about provisioning steps and admin users.
    """
    provisioning_steps = ProvisioningStepSerializer(many=True, read_only=True)
    admin_users = ClientAdminUserSerializer(many=True, read_only=True)
    provisioning_progress = serializers.SerializerMethodField()
    
    class Meta:
        model = ClientOrganization
        fields = [
            'id', 
            'name', 
            'description', 
            'organization_id', 
            'provisioning_status',
            'provisioning_started_at', 
            'provisioning_completed_at', 
            'contact_name',
            'contact_email', 
            'contact_phone', 
            'subscription_plan',
            'subscription_start_date', 
            'subscription_end_date', 
            'is_active',
            'created_at', 
            'updated_at', 
            'provisioning_steps', 
            'admin_users',
            'provisioning_progress',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_provisioning_progress(self, obj):
        """
        Calculate the provisioning progress as a percentage.
        """
        steps = obj.provisioning_steps.all()
        total_steps = steps.count()
        
        if total_steps == 0:
            return 0
        
        completed_steps = steps.filter(status='completed').count()
        return int((completed_steps / total_steps) * 100)


class DashboardMetricsSerializer(serializers.Serializer):
    """
    Serializer for dashboard metrics.
    """
    total_organizations = serializers.IntegerField()
    active_organizations = serializers.IntegerField()
    pending_provisioning_organizations = serializers.IntegerField()
    provisioning_organizations = serializers.IntegerField()
    inactive_organizations = serializers.IntegerField()
    organizations_by_status = serializers.DictField(child=serializers.IntegerField())
    total_admin_users = serializers.IntegerField()

    @classmethod
    def get_metrics(cls):
        """
        Calculate dashboard metrics.
        """
        # Get counts of organizations by status
        total_organizations = ClientOrganization.objects.count()
        active_organizations = ClientOrganization.objects.filter(is_active=True).count()
        pending_provisioning_organizations = ClientOrganization.objects.filter(
            provisioning_status=ProvisioningStatus.PENDING
        ).count()
        provisioning_organizations = ClientOrganization.objects.filter(
            provisioning_status=ProvisioningStatus.IN_PROGRESS
        ).count()
        inactive_organizations = ClientOrganization.objects.filter(
            is_active=False
        ).count()
        
        # Get organizations by status
        organizations_by_status = {
            status.value: ClientOrganization.objects.filter(provisioning_status=status.value).count()
            for status in ProvisioningStatus
        }
        
        # Get total admin users
        total_admin_users = ClientAdminUser.objects.filter(is_active=True).count()
        
        return {
            'total_organizations': total_organizations,
            'active_organizations': active_organizations,
            'pending_provisioning_organizations': pending_provisioning_organizations,
            'provisioning_organizations': provisioning_organizations,
            'inactive_organizations': inactive_organizations,
            'organizations_by_status': organizations_by_status,
            'total_admin_users': total_admin_users,
        }


class RecentActivitySerializer(serializers.ModelSerializer):
    """
    Serializer for recent activities.
    """
    target = serializers.SerializerMethodField()
    actor = serializers.SerializerMethodField()
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 
            'action', 
            'actor', 
            'target', 
            'timestamp'
            ]
    
    def get_target(self, obj):
        """
        Get the target of the activity.
        """
        if obj.client_organization:
            return obj.client_organization.name
        elif obj.resource_type and obj.resource_id:
            return f"{obj.resource_type} ({obj.resource_id})"
        return "Unknown"
    
    def get_actor(self, obj):
        """
        Get the actor of the activity.
        """
        return obj.user_email or "System"


class ClientOrganizationSummarySerializer(serializers.ModelSerializer):
    """
    Serializer for client organization summary.
    """
    admin_users_count = serializers.SerializerMethodField()
    provisioning_progress = serializers.SerializerMethodField()
    last_activity = serializers.SerializerMethodField()
    
    class Meta:
        model = ClientOrganization
        fields = [
            'id', 'name', 'status', 'created_at', 'admin_users_count',
            'provisioning_progress', 'last_activity'
        ]
    
    def get_admin_users_count(self, obj):
        """
        Get the count of admin users for the client organization.
        """
        return obj.admin_users.filter(is_active=True).count()
    
    def get_provisioning_progress(self, obj):
        """
        Calculate the provisioning progress as a percentage.
        """
        steps = obj.provisioning_steps.all()
        total_steps = steps.count()
        
        if total_steps == 0:
            return 100
        
        completed_steps = steps.filter(status='completed').count()
        return int((completed_steps / total_steps) * 100)
    
    def get_last_activity(self, obj):
        """
        Get the timestamp of the last activity for the client organization.
        """
        last_audit = obj.audit_logs.order_by('-timestamp').first()
        return last_audit.timestamp if last_audit else obj.updated_at


class ConnectionCacheMetricsSerializer(serializers.Serializer):
    """
    Serializer for connection string cache metrics.
    """
    hits = serializers.IntegerField()
    misses = serializers.IntegerField()
    total_requests = serializers.IntegerField()
    hit_rate_percent = serializers.FloatField()
    key_vault_calls = serializers.IntegerField()
    cache_size = serializers.IntegerField()
    uptime_seconds = serializers.FloatField()


#=================================================

class OrganizationSerializer(serializers.Serializer):
    """
    Serializer for organization data from Auth0.
    """
    name = serializers.CharField(required=True)
    slug = serializers.CharField(required=True, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    # SSO is a cloud-only (Auth0 WAAD) feature; on-prem never uses it. Optional
    # so on-prem org creation is not forced to submit Azure-AD SSO fields.
    sso_enabled = serializers.BooleanField(required=False, default=False)
    sso_settings = serializers.DictField(required=False, default=dict)
    infra_provider = serializers.CharField(required=True, allow_blank=True)
    infra_region = serializers.CharField(required=True, allow_blank=True)
    infra_config = serializers.DictField(required=True)
    feature_flags = serializers.DictField(required=False, default=dict)

    # Organization Profile Settings
    profile = serializers.DictField(required=True)

    def validate_name(self, value):
        """
        Validate the organization name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Organization name cannot be empty")

        org_name:str = value.strip()

        if org_name.isnumeric():
            raise serializers.ValidationError("Organisation names can't be completely numeric")

        if not re.match(r'^[a-zA-Z0-9_\- ]+$', org_name):
            raise serializers.ValidationError(
                "Organization name can only contain letters, numbers, spaces, hyphens, and underscores."
            )

        # validate the name in the client organization table for uniqueness
        existing_org = ClientOrganization.objects.filter(name=org_name).first()
        if existing_org:
            raise serializers.ValidationError("Organization name must be unique.")

        return org_name

    def validate_slug(self, value):
        """
        Validate the organization slug.
        """

        from django.utils.text import slugify
        from apps.core.infrastructure.registry import get_management_client

        if not value or not value.strip():
            raise serializers.ValidationError("Organization slug cannot be empty")

        slug:str = value.strip().lower()

        slug = slugify(slug)
        slug = re.sub(r'[^a-zA-Z0-9-]', '', slug)

        if not re.match(r'^[a-zA-Z0-9-]+$', slug):
            raise serializers.ValidationError(
                "Organization slug can only contain letters, numbers, hyphens."
            )
        
        # Check slug availability in identity provider (Auth0 on cloud — no-op on on-prem)
        idp_client = get_management_client()  # Auth0 (cloud) or Authentik (INFRA_PROVIDER=onpremise)

        if not idp_client.organization_slug_availability(slug):
            raise serializers.ValidationError("Organization slug is already taken.")

        # validate the slug in the client organization table for uniqueness
        existing_org = ClientOrganization.objects.filter(slug=slug).first()
        if existing_org:
            raise serializers.ValidationError("Organization slug must be unique.")

        return slug

    def validate_sso_settings(self, value):
        """
        Validate the SSO settings if SSO is enabled.
        """
        from apps.core.infrastructure.registry import get_management_client
        
        sso_enabled = None
        if hasattr(self, 'initial_data'):
            sso_enabled = self.initial_data.get('sso_enabled', False)
        elif hasattr(self, 'parent') and hasattr(self.parent, 'initial_data'):
            sso_enabled = self.parent.initial_data.get('organization', {}).get('sso_enabled', False)
    
        # Convert string 'true'/'false' to boolean if needed
        if isinstance(sso_enabled, str):
            sso_enabled = sso_enabled.lower() == 'true'
            
        if sso_enabled:
            required_fields = [
                'connection_name', 
                'display_name', 
                'tenant_domain',
                'client_id', 
                'client_secret'
            ]
            for field in required_fields:
                if field not in value:
                    raise serializers.ValidationError(f"SSO setting '{field}' is required")

            if not value.get('connection_name'):
                raise serializers.ValidationError("SSO setting 'connection_name' is required")
            
            # Check connection name availability in identity provider (cloud only — no-op on on-prem)
            idp_client = get_management_client()  # Auth0 (cloud) or Authentik (INFRA_PROVIDER=onpremise)

            if not idp_client.connection_name_availability(value.get('connection_name')):
                raise serializers.ValidationError("SSO setting 'connection_name' is already taken.")

        return value
    
    def validate_infra_provider(self, value):

        from apps.multi_tenancy.enums import CloudProvider

        if not value or not value.strip():
            raise serializers.ValidationError("Infrastructure provider cannot be empty")

        if not CloudProvider.is_valid_provider(value):
            raise serializers.ValidationError("Invalid infrastructure provider.")

        return value.strip()
    
    def validate_infra_region(self, value):

        from apps.multi_tenancy.service import InfraProviderService
        
        if not value or not value.strip():
            raise serializers.ValidationError("Infrastructure region cannot be empty")

        value = value.strip()

        provider = None
        if hasattr(self, 'initial_data'):
            provider = self.initial_data.get('infra_provider', None)
        elif hasattr(self, 'parent') and hasattr(self.parent, 'initial_data'):
            provider = self.parent.initial_data.get('organization', {}).get('infra_provider', None)

        constants = InfraProviderService.get_infra_constants(provider)
        if value not in constants.region:
            raise serializers.ValidationError(f"Invalid infrastructure region for {provider}: {value}")

        return value.strip()

    def validate_infra_config(self, value):
        from apps.multi_tenancy.service import InfraProviderService

        provider = None
        if hasattr(self, 'initial_data'):
            provider = self.initial_data.get('infra_provider', None)
        elif hasattr(self, 'parent') and hasattr(self.parent, 'initial_data'):
            provider = self.parent.initial_data.get('organization', {}).get('infra_provider', None) 

        resources = value.get('resources', {})

        # Create flow: every required field (e.g. database_name) must be present
        # and non-blank, so a bad config fails here instead of later in the
        # provisioning task.
        status, errors = InfraProviderService.validate_infra_config(provider, resources, enforce_required=True)
        if not status:
            raise serializers.ValidationError(f"Invalid infrastructure configuration: {errors}")

        sanitized_value = InfraProviderService.sanitize_infra_config(provider, resources)
        print("Sanitized infra config:", value)

        return {
            'resources': sanitized_value
        }

    def validate_feature_flags(self, value):
        from apps.multi_tenancy.service import FeatureFlagService

        provider = None
        if hasattr(self, 'initial_data'):
            provider = self.initial_data.get('infra_provider', None)
        elif hasattr(self, 'parent') and hasattr(self.parent, 'initial_data'):
            provider = self.parent.initial_data.get('organization', {}).get('infra_provider', None)

        status, errors = FeatureFlagService.validate_feature_flags(provider, value)
        if not status:
            raise serializers.ValidationError(f"Invalid feature flags: {errors}")

        return FeatureFlagService.sanitize_feature_flags(provider, value)

    def validate_profile(self, value):

        #  Sanitize the required fields
        allowed_fields = ['currency_code']

        if not value:
            return {}

        if not isinstance(value, dict):
            raise serializers.ValidationError("Profile settings must be a dictionary.")

        sanitized_settings = {k: v for k, v in value.items() if k in allowed_fields}

        # Ensure currency_code is valid if provided
        currency_code = sanitized_settings.get('currency_code', None)
        if currency_code:
            from babel import Locale
            # 1. Parse the locale identifier to get the Locale object
            locale_obj = Locale.parse('en_US')

            # 2. Get all known currency codes for that locale
            # locale_obj.currencies is a mapping of codes to localized names.
            currency_codes = sorted(locale_obj.currencies.keys())

            if currency_code not in currency_codes:
                raise serializers.ValidationError("Invalid currency code provided.")

        return sanitized_settings

    def validate(self, attrs):
        """
        Object-level validation.
        """
        sso_enabled = attrs.get('sso_enabled', False)
        sso_settings = attrs.get('sso_settings', {})

        profile = attrs.get('profile', {})

        if sso_enabled and not sso_settings:
            raise serializers.ValidationError("SSO settings are required when SSO is enabled")

        if not profile:
            raise serializers.ValidationError("Profile settings are required.")

        return attrs

class AdminSerializer(serializers.Serializer):
    """
    Serializer for admin user data.
    """
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    password = serializers.CharField()
    phone_number = serializers.CharField(required=False, allow_blank=True, allow_null=True)


    def validate_email(self, value):
        """
        Validate the email format.
        """
        from apps.core.infrastructure.registry import get_management_client
        
        try:
            serializers.EmailField().run_validation(value)
        except serializers.ValidationError:
            raise serializers.ValidationError("Invalid email format")

        # Check email availability in identity provider (Auth0 on cloud, Authentik on on-prem)
        idp_client = get_management_client()  # Auth0 (cloud) or Authentik (INFRA_PROVIDER=onpremise)

        if not idp_client.check_user_availability(value):
            raise serializers.ValidationError("Email is already registered.")

        existing_user = AdminUser.objects.filter(email__iexact=value.strip()).first()
        if existing_user:
            raise serializers.ValidationError("This email is already registered with another user.")
        
        return value
    
    def validate_first_name(self, value):
        """
        Validate the first name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("First name cannot be empty")
        
        first_name:str = value.strip()

        # Reject if entirely numeric
        if first_name.isnumeric():
            raise serializers.ValidationError("First name cannot be entirely numeric")
        
        # Check if it contains at least one alphabetic character
        if not any(c.isalpha() for c in first_name):
            raise serializers.ValidationError("First name must contain at least one letter")
        
        return first_name
    
    def validate_last_name(self, value):
        """
        Validate the last name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Last name cannot be empty")
        
        return value.strip()
    
    def validate_password(self, value):
        """
        Validate the password
        """

        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long.")
        
        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError("Password must contain at least one uppercase letter.")
        
        if not re.search(r'[a-z]', value):
            raise serializers.ValidationError("Password must contain at least one lowercase letter.")
        
        if not re.search(r'[0-9]', value):
            raise serializers.ValidationError("Password must contain at least one number.")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError("Password must contain at least one special character.")
        
        return value

    def validate_phone_number(self, value):
        if not value or not str(value).strip():
            return None
        normalized = str(value)
        
        from apps.core.models import validate_phone_number
        validate_phone_number(normalized)  # raises django ValidationError on invalid
        return normalized

    def validate(self, attrs):
        """
        Object-level validation.
        """

        return attrs


class Auth0OrganizationWithAdminSerializer(serializers.Serializer):
    """
    Serializer for creating a new organization in Auth0 and a new admin user with direct password setup.
    """
    organization = OrganizationSerializer(
        required=True
    )
    admin = AdminSerializer(
        required=True
    )


class OrganizationEditSerializer(serializers.Serializer):
    """
    Serializer for organization data from Auth0.
    """
    name = serializers.CharField(required=True)
    description = serializers.CharField(required=False, allow_blank=True)
    infra_config = serializers.DictField(required=True)
    feature_flags = serializers.DictField(required=False, default=dict)

    # Organization Profile Settings
    profile = serializers.DictField(required=True)

    def validate_name(self, value):
        """
        Validate the organization name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Organization name cannot be empty")

        org_name:str = value.strip()

        if org_name.isnumeric():
            raise serializers.ValidationError("Organisation names can't be completely numeric")

        if not re.match(r'^[a-zA-Z0-9_\- ]+$', org_name):
            raise serializers.ValidationError(
                "Organization name can only contain letters, numbers, spaces, hyphens, and underscores."
            )

        edit_org = self.context.get('client_organization', None)

        # validate the name in the client organization table for uniqueness
        existing_org = ClientOrganization.objects.filter(name=org_name).exclude(id=edit_org.id).first()
        if existing_org:
            raise serializers.ValidationError("Organization name must be unique.")

        return org_name

    def validate_infra_config(self, value):
        from apps.multi_tenancy.enums import CloudProvider
        from apps.multi_tenancy.service import InfraProviderService

        # if the infrastructure configuration is not same as before, raise error
        edit_org = self.context.get('client_organization', None)
        if not edit_org:
            raise serializers.ValidationError("Client organization context is required for editing.")

        infra_provider:InfraProvider = edit_org.infra_provider
        existing_resources = infra_provider.resources or {}

        resources = value.get('resources', {})

        status, errors = InfraProviderService.validate_infra_config(infra_provider.provider, resources)
        if not status:
            raise serializers.ValidationError(f"Invalid infrastructure configuration: {errors}")

        # On-prem persists ONLY non-secret metadata to InfraProvider.resources —
        # DB user/password and bring-your-own storage keys live in the vault only
        # (see onprem_metadata_resource). Merge the last-submitted values back in
        # here so the comparison below is against the real current value instead
        # of None, which would otherwise look like a change on every edit.
        if infra_provider.provider == CloudProvider.ONPREM:
            from apps.multi_tenancy.services.onprem import read_provisioning_input

            vault_input = read_provisioning_input(str(edit_org.id))
            existing_resources = {
                resource_name: {**vault_input.get(resource_name, {}), **resource_config}
                for resource_name, resource_config in existing_resources.items()
            }

        resource_schemas = InfraProviderService.form_builder_schema_for(infra_provider.provider).get('resources', {})

        # Validate each resource against provisioning status
        for resource_name, new_resource_config in resources.items():
            # Check if resource exists in existing configuration
            if resource_name not in existing_resources:
                # New resource being added - allow it
                continue

            existing_resource_config = existing_resources.get(resource_name, {})

            # Check if the resource is provisioned [if the variable is not available then assume it is provisioned]
            is_provisioned = existing_resource_config.get('provisioned', True)

            if is_provisioned:
                # Resource is provisioned - validate no changes are made to fields
                # that are locked post-provision. Fields the schema marks
                # `editable_after_provision` (e.g. on-prem DB host/port/user/
                # password — credentials are legitimately rotatable) are exempt;
                # only fields without that flag (e.g. database_name) are immutable.
                properties = resource_schemas.get(resource_name, {}).get('properties', {})

                for field, new_value in new_resource_config.items():
                    if properties.get(field, {}).get('editable_after_provision'):
                        continue

                    old_value = existing_resource_config.get(field)
                    if old_value != new_value:
                        error_msg = (
                            f"Resource '{resource_name}' is already provisioned and cannot be modified. "
                            f"Attempted to change field '{field}' from '{old_value}' to '{new_value}'."
                        )
                        raise serializers.ValidationError({resource_name: error_msg})

            # If not provisioned, allow modifications - form_builder schema already validates allowed fields

        sanitized_value = InfraProviderService.sanitize_infra_config(infra_provider.provider, resources)

        return {
            'resources': sanitized_value
        }

    def validate_feature_flags(self, value):
        from apps.multi_tenancy.service import FeatureFlagService

        edit_org = self.context.get('client_organization', None)
        if not edit_org:
            raise serializers.ValidationError("Client organization context is required for editing.")

        provider = edit_org.infra_provider.provider

        status, errors = FeatureFlagService.validate_feature_flags(provider, value)
        if not status:
            raise serializers.ValidationError(f"Invalid feature flags: {errors}")

        return FeatureFlagService.sanitize_feature_flags(provider, value)

    def validate_profile(self, value):

        #  Sanitize the required fields
        allowed_fields = ['currency_code']

        if not value:
            return {}

        if not isinstance(value, dict):
            raise serializers.ValidationError("Profile settings must be a dictionary.")

        sanitized_settings = {k: v for k, v in value.items() if k in allowed_fields}

        # Ensure currency_code is valid if provided
        currency_code = sanitized_settings.get('currency_code', None)
        if currency_code:
            from babel import Locale
            # 1. Parse the locale identifier to get the Locale object
            locale_obj = Locale.parse('en_US')

            # 2. Get all known currency codes for that locale
            # locale_obj.currencies is a mapping of codes to localized names.
            currency_codes = sorted(locale_obj.currencies.keys())

            if currency_code not in currency_codes:
                raise serializers.ValidationError("Invalid currency code provided.")

        return sanitized_settings

    def validate(self, attrs):
        """
        Object-level validation.
        """
        return attrs

class AdminEditSerializer(serializers.Serializer):
    """
    Serializer for admin user data.
    """
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    phone_number = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    def validate_first_name(self, value):
        """
        Validate the first name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("First name cannot be empty")
        
        first_name:str = value.strip()

        if first_name.isnumeric() or not first_name.isalnum():
            raise serializers.ValidationError("First name cannot be entirely numeric. can be alphanumeric !")
        
        return first_name
    
    def validate_last_name(self, value):
        """
        Validate the last name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Last name cannot be empty")
        
        return value.strip()

    def validate_phone_number(self, value):
        if not value or not str(value).strip():
            return None
        
        normalized = str(value)
        
        from apps.core.models import validate_phone_number
        validate_phone_number(normalized)  # raises django ValidationError on invalid
        return normalized

    def validate(self, attrs):
        """
        Object-level validation.
        """

        return attrs


class Auth0OrganizationWithAdminEditSerializer(serializers.Serializer):
    """
    Serializer for creating a new organization in Auth0 and a new admin user with direct password setup.
    """
    organization = OrganizationEditSerializer(
        required=True
    )
    admin = AdminEditSerializer(
        required=True
    )
   

