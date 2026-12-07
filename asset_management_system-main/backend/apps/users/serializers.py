from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.contrib.contenttypes.models import ContentType
import re

from apps.core.utils.mixins import ReadOnlySerializerMixin

from .models import (
    Role,
    Permission,
    RolePermission,
    RoleCategoryAccess,
    RoleLocationAccess,
    RoleStatusVisibility,
    RoleDepartmentAccess,
    UserRoleAssignment,
    UserProfile
)
from apps.company.models import Department
from apps.master.models import Location
from apps.core.company_context import get_current_company_id
from apps.users.services.user_service import get_screens_permissions_for_user

User = get_user_model()

class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for the UserProfile model.
    """

    class Meta:
        model = UserProfile
        fields = "__all__"
        read_only_fields = ["id", "user"]

class UserBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    reporting_manager_name = serializers.CharField(source='reporting_manager.username', read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'company',
            'reporting_manager',
            'reporting_manager_name'
        ]

class UserDropDownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for user dropdown list: returns only id, name and email.
    """
    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'name', 'email']

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}" if obj.first_name and obj.last_name else obj.username

class UserSerializer(serializers.ModelSerializer):

    company_details = serializers.SerializerMethodField(read_only=True)
    reporting_manager_details = UserDropDownSerializer(source='reporting_manager', read_only=True)
    reporting_manager_detail = UserDropDownSerializer(source='reporting_manager', read_only=True)
    roles = serializers.SerializerMethodField(read_only=True)
    role = serializers.UUIDField(required=False, write_only=True, allow_null=True)
    role_detail = serializers.SerializerMethodField(read_only=True)
    permissions = serializers.SerializerMethodField(read_only=True)
    additional_info = UserProfileSerializer(source="profile", required=False)

    phone_number_detail = serializers.JSONField(source="get_phone_number_data", read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'position',
            'employee_id',
            'phone_number',
            'phone_number_detail',
            'reporting_manager',
            'reporting_manager_details',
            'reporting_manager_detail',
            'is_active',
            'is_superuser',
            'is_staff',
            'has_app_access',
            'company',
            'company_details',
            'roles',
            'role',
            'role_detail',
            'permissions',
            'auth0_user_id',
            'invite_status',
            'invitation_sent_at',
            'invitation_accepted_at',
            'last_login',
            'additional_info'
        ]

        read_only_fields = [
            'id',
            'username',
            'company',
            'email',
            'invite_status',
            # Creation-time-only: settable only via Auth0UserInviteSerializer
            # at user creation, never editable afterward.
            'has_app_access',
            # Stamped by Auth0UserMeView on each /auth0/me/ call (first call
            # after login); never editable through this serializer.
            'last_login',
            ]
        
    def get_company_details(self, obj):
        from apps.company.serializers import CompanyBasicInfoSerializer
        if obj.company:
            return CompanyBasicInfoSerializer(obj.company).data
        return None

    def get_roles(self, obj):

        from .serializers import RoleBasicInfoSerializer

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        return RoleBasicInfoSerializer(roles, many=True).data

    def get_role_detail(self, obj):
        from .serializers import RoleBasicInfoSerializer

        # Get all Role instances via UserRoleAssignment
        userrole_instance = obj.role_assignments.first()

        if userrole_instance is None:
            return None

        return RoleBasicInfoSerializer(userrole_instance.role, many=False).data

    def get_permissions(self, obj):

        from .serializers import RolePermissionBasicInfoSerializer

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        role_permissions = RolePermission.objects.filter(role__in=roles).select_related(
            'role', 'permission',
        )

        return RolePermissionBasicInfoSerializer(role_permissions, many=True).data

    def validate_email(self, value):

        # implement the email validation logic
        if not value:
            raise serializers.ValidationError("Email is mandatory.")
        
        try:
            serializers.EmailField().run_validation(value)
        except serializers.ValidationError:
            raise serializers.ValidationError("Invalid email format")

        return value.strip().lower()

    def validate_username(self, value):
        
        if value is None:
            raise serializers.ValidationError("Username cannot be null.")

        return value

    def validate(self, attrs):

        from apps.core.infrastructure.registry import get_management_client

        reporting_manager = attrs.get('reporting_manager')
        employee_id = attrs.get('employee_id')
        email = attrs.get('email')
        role = attrs.get('role')

        # Validate email on creation and if it's being updated
        if email is not None:
            qs = User.objects.filter(email__iexact=email)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)

            if self.instance and self.instance.email != email:
                raise serializers.ValidationError({'email': "Email cannot be changed."})
            
            if not self.instance:
                # Check availability in identity provider (Auth0 on cloud, Authentik on on-prem)
                idp_client = get_management_client()

                if not idp_client.check_user_availability(email):
                    raise serializers.ValidationError("Email is already registered.")

            if qs.exists():
                raise serializers.ValidationError({'email': "This email is already registered with another user."})

        # Validate employee_id uniqueness if it's being updated or created
        if employee_id:
            qs = User.objects.filter(employee_id=employee_id)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)

            if qs.exists():
                raise serializers.ValidationError({'employee_id': "Employee ID already exists."})

        if reporting_manager is not None:
            
            if self.instance and reporting_manager.id == self.instance.id:
                raise serializers.ValidationError({'reporting_manager': "A User cannot be its own Reporting Manager."})

            # Detect circular refs
            ancestor = reporting_manager
            while ancestor:
                if self.instance and ancestor.id == self.instance.id:
                    raise serializers.ValidationError({'reporting_manager': "Circular reference in Reporting Manager hierarchy."})
                ancestor = ancestor.reporting_manager

        if role is not None:
            role_instance = Role.objects.filter(id=role).first()
            if not role_instance:
                raise serializers.ValidationError({'role': "Invalid Role ID."})
            
            attrs['role'] = role_instance

        return attrs
    
    def create(self, validated_data):

        profile_data = validated_data.pop("profile", None)  # data from 'additional_info'
        role = validated_data.pop("role", None)

        # Disable the user with is_active disabled
        validated_data['is_active'] = False

        user = User.objects.create(**validated_data)

        # Handle UserProfile creation
        if profile_data is not None:
            UserProfile.objects.create(user=user, **profile_data)
        # Handle UserRoleAssignment creation
        if role is not None:
            UserRoleAssignment.objects.create(user=user, role=role)

        return user

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)  # data from 'additional_info'

        role_explicitly_set = 'role' in validated_data
        role = validated_data.pop("role", None)

        # Only touch role assignments when the role field was explicitly provided
        if role_explicitly_set:
            UserRoleAssignment.objects.filter(user=instance).delete()
            if role is not None:
                UserRoleAssignment.objects.create(user=instance, role=role)

        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Handle UserProfile creation or update
        if profile_data is not None:
            profile, created = UserProfile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance
    
class UserMeWebSerializer(serializers.ModelSerializer):

    from apps.company.serializers import CompanyBasicInfoSerializer

    company_details = CompanyBasicInfoSerializer(source='company', read_only=True)
    reporting_manager_details = UserDropDownSerializer(source='reporting_manager', read_only=True)    
    roles = serializers.SerializerMethodField(read_only=True)
    permissions = serializers.SerializerMethodField(read_only=True)
    allowed_ui_actions = serializers.SerializerMethodField(read_only=True)
    additional_info = UserProfileSerializer(source="profile")

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'position',
            'employee_id',
            'phone_number',
            'reporting_manager',
            'reporting_manager_details',
            'is_active',
            'is_superuser',
            'is_staff',
            'company',
            'company_details',
            'roles',
            'permissions',
            'auth0_user_id',
            'invitation_sent_at',
            'invitation_accepted_at',
            'additional_info',
            'allowed_ui_actions'
        ]

        read_only_fields = [
            'id',
            'username',
            'company',
            'email',
            ]


    def get_roles(self, obj):

        from .serializers import RoleBasicInfoSerializer

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        return RoleBasicInfoSerializer(roles, many=True).data

    def get_permissions(self, obj):

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        role_permissions = RolePermission.objects.filter(role__in=roles).select_related(
            'role', 'permission',
        ).values_list(
            'permission__entity_type', 
            'permission__action'
        ).distinct()
        
        # Group permissions by entity type
        permissions_dict = {}
        for entity_type, action in role_permissions:
            if entity_type not in permissions_dict:
                permissions_dict[entity_type] = []
            if action not in permissions_dict[entity_type]:
                permissions_dict[entity_type].append(action)
        
        return permissions_dict
    
    def get_allowed_ui_actions(self, obj):

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        permissions = list(RolePermission.objects.filter(role__in=roles).select_related(
            'role', 'permission',
        ).values_list(
            'permission__action', 
            'permission__entity_type'
        ).distinct())
        
        return get_screens_permissions_for_user(permissions)

    def validate_email(self, value):

        # implement the email validation logic
        return value

    def validate_username(self, value):
        
        if value is None:
            raise serializers.ValidationError("Username cannot be null.")

        return value

    def validate_reporting_manager(self, value):

        if value is None:
            return value

        company_id = get_current_company_id()

        if not User.objects.filter(id=value.id, company_id=company_id).exists():
            raise serializers.ValidationError("Invalid User ID of this company.")
        
        if value:
            if self.instance and value.id == self.instance.id:
                raise serializers.ValidationError("A User cannot be its own Reporting Manager.")
            # Detect circular refs
            ancestor = value
            while ancestor:
                if self.instance and ancestor.id == self.instance.id:
                    raise serializers.ValidationError("Circular reference in Reporting Manager hierarchy.")
                ancestor = ancestor.reporting_manager
        return value

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)  # data from 'additional_info'

        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Handle UserProfile creation or update
        if profile_data is not None:
            profile, created = UserProfile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance
    


class UserMeMobileSerializer(ReadOnlySerializerMixin,serializers.ModelSerializer):

    from apps.company.serializers import CompanyBasicInfoSerializer

    company_details = CompanyBasicInfoSerializer(source='company', read_only=True)
    reporting_manager_details = UserBasicInfoSerializer(source='reporting_manager', read_only=True)    
    role = serializers.SerializerMethodField(read_only=True)
    permissions = serializers.SerializerMethodField(read_only=True)
    additional_info = UserProfileSerializer(source="profile")
    allowed_ui_actions = serializers.SerializerMethodField(read_only=True)

    # Additionally, Adding the CF entity mappings in /auth0/me endpoint 
    entity_content_types = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'position',
            'employee_id',
            'phone_number',
            'reporting_manager',
            'reporting_manager_details',
            'is_active',
            'is_superuser',
            'is_staff',
            'company',
            'company_details',
            'role',
            'permissions',
            'auth0_user_id',
            'invitation_sent_at',
            'invitation_accepted_at',
            'additional_info',
            'allowed_ui_actions',
            'entity_content_types',
        ]

        read_only_fields = [
            'id',
            'username',
            'company',
            'email',
            ]

    def get_entity_content_types(self, obj):

        from django.contrib.contenttypes.models import ContentType
        from apps.custom_forms.models import CUSTOMFORMS_ENTITY_MAPPING

        data = {}
        for entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
            ct = ContentType.objects.get_for_model(model_class)
            data[entity_type.value] = {
                "label": str(model_class._meta.verbose_name).title(),
                "content_type_id": ct.id,
            }
        return data

    def get_role(self, obj):

        from .serializers import RoleBasicInfoSerializer

        # Get all Role instances via UserRoleAssignment
        role_qs = UserRoleAssignment.objects.filter(user=obj).values_list('role_id', flat=True)

        role_qs = Role.objects.filter(id__in=role_qs).select_related('company').first()
        
        return RoleBasicInfoSerializer(role_qs).data
    
    def get_permissions(self, obj):
        """
        Get user permissions grouped by entity type.
        Returns a dictionary where keys are entity types and values are lists of actions.
        Example: {"asset": ["add", "edit", "delete", "view"], "department": ["add", "view"]}
        """
        # Get all Role instances via UserRoleAssignment
        user_role_ids = UserRoleAssignment.objects.filter(user=obj).values_list('role_id', flat=True)
        
        # Get role permissions with related permission data
        role_permissions = RolePermission.objects.filter(
            role_id__in=user_role_ids
        ).select_related('permission').values_list(
            'permission__entity_type', 
            'permission__action'
        ).distinct()
        
        # Group permissions by entity type
        permissions_dict = {}
        for entity_type, action in role_permissions:
            if entity_type not in permissions_dict:
                permissions_dict[entity_type] = []
            if action not in permissions_dict[entity_type]:
                permissions_dict[entity_type].append(action)
        
        return permissions_dict
    
    def get_allowed_ui_actions(self, obj):

        # Get all Role instances via UserRoleAssignment
        role_assignments = obj.role_assignments.all()

        roles = [assignment.role for assignment in role_assignments]
        
        permissions = list(RolePermission.objects.filter(role__in=roles).select_related(
            'role', 'permission',
        ).values_list(
            'permission__action', 
            'permission__entity_type'
        ).distinct())
        
        return get_screens_permissions_for_user(permissions)

    
class UserMobileListSerializer(UserSerializer):
    reporting_manager = serializers.CharField(source='reporting_manager.name', default=None)
    
    class Meta(UserSerializer.Meta):
        fields = [
            "id",
            "username",
            'first_name',
            'last_name',
            'email',
            'employee_id',
            'roles',
            'phone_number',
            'reporting_manager',
        ]


class UserMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """
    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name"]

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}" if obj.first_name and obj.last_name else obj.username


class UserWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """
    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name"]

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}" if obj.first_name and obj.last_name else obj.username


class Auth0UserCreateSerializer(serializers.Serializer):
    """
    Serializer for creating a new user in Auth0.
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    company_id = serializers.UUIDField(required=False)
    
    def validate_password(self, value):
        """
        Validate that the password meets Auth0 requirements.
        
        Args:
            value: The password to validate.
            
        Returns:
            str: The validated password.
            
        Raises:
            serializers.ValidationError: If the password doesn't meet requirements.
        """
        # Check if password is at least 8 characters
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long.")
        
        # Check if password contains at least one uppercase letter
        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError("Password must contain at least one uppercase letter.")
        
        # Check if password contains at least one lowercase letter
        if not re.search(r'[a-z]', value):
            raise serializers.ValidationError("Password must contain at least one lowercase letter.")
        
        # Check if password contains at least one number
        if not re.search(r'[0-9]', value):
            raise serializers.ValidationError("Password must contain at least one number.")
        
        # Check if password contains at least one special character
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError("Password must contain at least one special character.")
        
        return value

class RequiredRoleField(serializers.UUIDField):
    """UUID role field where a blank string counts as missing, not as an invalid UUID."""

    def to_internal_value(self, data):
        if isinstance(data, str) and not data.strip():
            self.fail('required')
        return super().to_internal_value(data)


class Auth0UserInviteSerializer(serializers.Serializer):
    """
    Serializer for inviting a new user to Auth0 organization.
    """
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    company_id = serializers.UUIDField(required=False)
    # Mandatory (VAMSG-1798): every invited / directly created user — single,
    # bulk upload, without application access, or after workflow approval —
    # enters the system with the role chosen here. There is no default role.
    # A blank bulk-upload cell arrives as None and gets the same message.
    role = RequiredRoleField(error_messages={
        'required': 'Role is required.',
        'null': 'Role is required.',
        'invalid': 'Invalid Role ID.',
    })
    # Optional — allow_null because bulk upload sends a blank cell as None.
    reporting_manager = serializers.UUIDField(required=False, allow_null=True)
    employee_id = serializers.CharField(required=False)
    position = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=100)
    # Mandatory for user creation — matches the invite form's validation schema
    # and the bulk-upload template's required-column highlighting. The model
    # field stays nullable for legacy rows; see User.SYSTEM_FIELD_DEFINITIONS.
    phone_number = serializers.CharField()
    language = serializers.CharField(required=False, default='en')   # set default = en
    # Optional: present only for orgs whose user_creation_mode allows direct
    # creation. When provided, the user is created active with this password
    # instead of being emailed an invite (see UserWorkflowHandler._create_user_entity).
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    # Creation-time-only toggle: when False, no login profile is created for
    # this user (no IdP account, no invite, no password) — see
    # UserWorkflowHandler._create_user_entity and, for bulk upload, the
    # "Application Access" column handled in _bulk_create_users. Writable only
    # here. allow_null because a blank bulk-upload cell arrives as None, which
    # validate_has_app_access() turns into the default True. The "invalid"
    # message names the bulk-upload column, since a pasted value that isn't
    # Yes/No is the only way a non-boolean reaches this field.
    has_app_access = serializers.BooleanField(
        required=False,
        default=True,
        allow_null=True,
        error_messages={'invalid': "Application Access must be Yes or No."},
    )

    class Meta:
        # Required by bulk upload tasks (e.g. build_constraint_cache) which
        # access serializer_class.Meta.model even for non-ModelSerializer classes.
        model = User

    def validate_password(self, value):
        """
        Only enforce complexity when a password was actually submitted — orgs
        in invite-only mode never send this field.
        """
        if not value:
            return None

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

    def validate_has_app_access(self, value):
        """
        A blank value (bulk-upload empty cell) means the default: app access.
        Must be normalised here — validate() and the creation code treat a
        falsy has_app_access as "no login profile".
        """
        return True if value is None else value

    def validate_role(self, value):
        """
        Validate that the role exists and is active.
        """
        role = Role.objects.filter(id=value).first()
        if not role:
            raise serializers.ValidationError("Invalid Role ID.")
        if not role.is_active:
            raise serializers.ValidationError("The selected role is inactive.")

        return value

    def validate_email(self, value):
        """
        Validate the email format.
        """
        if not value:
            raise serializers.ValidationError("Email is mandatory for user invitation.")

        try:
            serializers.EmailField().run_validation(value)
        except serializers.ValidationError:
            raise serializers.ValidationError("Invalid email format")

        existing_user = User.objects.filter(email__iexact=value.strip()).first()
        if existing_user:
            raise serializers.ValidationError("This email is already registered with another user.")

        return value


    def validate_reporting_manager(self, value):
        """
        Validate that the reporting manager exists, is active, and has
        application access — a profile-only user (has_app_access=False)
        can't be someone's reporting manager.
        """

        if not value:
            return None

        manager = User.objects.filter(id=value).first()
        if not manager:
            raise serializers.ValidationError("Invalid User ID.")

        from apps.core.validators import validate_user_has_app_access
        validate_user_has_app_access(manager, label="reporting managers")

        # As we are inviting the new user, it doesn't create circular references.

        return value

    def validate_employee_id(self, value):
        
        if value is None:
            return value

        if User.objects.filter(employee_id=value).exists():
            raise serializers.ValidationError("Employee ID already exists.")

        return value

    def validate_phone_number(self, value):
        """
        Enforce E.164 with an explicit country code at validation time.

        Without this, an invalid number (e.g. no leading '+') passes validation
        and only blows up later in PhoneNumberField.get_prep_value() during the
        INSERT — which, for bulk upload, surfaces as a row that is silently not
        created. Validating here turns it into a per-row error the uploader sees.
        """
        if value is None or not str(value).strip():
            raise serializers.ValidationError("Phone number is mandatory for user invitation.")

        normalized = str(value).strip()

        from apps.core.models import validate_phone_number
        validate_phone_number(normalized)  # raises django ValidationError on invalid
        return normalized

    def validate(self, attrs):
        """
        Enforce the org's user_creation_mode against whether a password was
        submitted. Runs for both the single-invite endpoint and every row of
        a bulk upload: bulk upload validates every row before creating any of
        them (see process_bulk_upload_task's "only create if ALL records are
        valid" gate), so a mode mismatch here fails the whole batch with a
        clear per-row error — rows are never silently skipped during creation
        for this reason.

        Skipped entirely when has_app_access is False: that user gets no login
        profile at all (see UserWorkflowHandler._create_user_entity), so no
        password is ever required or accepted regardless of the org's
        user_creation_mode.
        """
        if not attrs.get('has_app_access', True):
            return attrs

        from apps.company.models import Company
        from apps.core.company_context import get_current_company_id
        from apps.multi_tenancy.enums import UserCreationMode
        from apps.multi_tenancy.helper import get_user_creation_mode

        company_id = get_current_company_id()
        company = Company.objects.filter(id=company_id).first() if company_id else None
        mode = get_user_creation_mode(company)

        password = attrs.get('password')
        if password and mode == UserCreationMode.INVITE:
            raise serializers.ValidationError({
                'password': "Direct user creation is not enabled for this organization."
            })
        if not password and mode == UserCreationMode.DIRECT:
            raise serializers.ValidationError({
                'password': "This organization requires a password to create users directly."
            })

        return attrs


# Role Management Serializers

class RoleBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Basic Serializer for the Role model, used for nested representations.
    """

    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'role_type', 'is_system_role', 'company']


class RoleMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for role dropdown list: returns only id and name.
    """
    class Meta:
        model = Role
        fields = ["id", "name"]


class RoleWebDropdownSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for role dropdown list: returns only id and name.
    """
    class Meta:
        model = Role
        fields = ["id", "name"]
        

class RoleSerializer(serializers.ModelSerializer):
    """
    Serializer for listing, creating, and updating roles.
    """
    user_count = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Role
        fields = [
            'id',
            'name',
            'description',
            'company',
            'is_system_role',
            'role_type',
            'user_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'is_system_role',
            'role_type',
            'user_count',
            'created_at',
            'updated_at',
        ]

    def get_user_count(self, obj):
        """
        Returns the number of users assigned to this role.
        """
        return obj.user_assignments.count()

    def validate(self, data):
        """
        Ensure role name is unique within the company.
        Prevent system roles from being modified.
        """
        name = data.get('name', getattr(self.instance, 'name', None))
        company = data.get('company', getattr(self.instance, 'company', None))
        instance = self.instance

        # Check name uniqueness
        if name and company:
            qs = Role.objects.filter(name=name, company=company)
            if instance:
                qs = qs.exclude(id=instance.id)

            if qs.exists():
                raise serializers.ValidationError(
                    _("A role with this name already exists in this company.")
                )

        # Prevent updates to system roles
        if instance and instance.is_system_role:
            raise serializers.ValidationError(
                _("System roles cannot be modified.")
            )

        return data

    def create(self, validated_data):
        """
        Creates a new role, using context for company and user tracking.
        """
        request = self.context.get('request')
        user = request.user if request else None
        company_id = validated_data.get('company') or self.context.get('company_id')
        role_type = validated_data.get('role_type') or 'custom'

        role = Role.objects.create(
            name=validated_data['name'],
            description=validated_data.get('description', ''),
            company_id=company_id,
            is_system_role=False,
            role_type=role_type,
            created_by=user,
            updated_by=user,
        )
        return role

    def update(self, instance, validated_data):
        """
        Updates an existing role.
        """
        user = self.context.get('request').user
        instance.name = validated_data.get('name', instance.name)
        instance.description = validated_data.get('description', instance.description)
        instance.updated_by = user
        instance.save()
        
        return instance

class RoleMobileListSerializer(RoleSerializer):
    class Meta(RoleSerializer.Meta):
        fields = [
            "id",
            "name",
            "description",
            "role_type",
            # "location",
            # "status" 
        ]

class PermissionBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for creating and updating permissions.
    """
    class Meta:
        model = Permission
        fields = ['id', 'name', 'description']

class PermissionSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating permissions.
    """
    class Meta:
        model = Permission
        fields = ['id', 'name', 'description', 'action', 'entity_type']
        read_only_fields = ['id', 'name']

    def validate(self, data):
        """
        Ensure the (action, entity_type) combo is unique.
        Also set name as action_entitytype.
        """
        action = data.get('action', getattr(self.instance, 'action', None))
        entity_type = data.get('entity_type', getattr(self.instance, 'entity_type', None))
        instance = self.instance

        if action and entity_type:
            qs = Permission.objects.filter(action=action, entity_type=entity_type)
            if instance:
                qs = qs.exclude(id=instance.id)

            if qs.exists():
                raise serializers.ValidationError(
                    _("A permission with this action and entity type already exists.")
                )

            # Auto-generate name if both are available
            data['name'] = f"{action}_{entity_type}"

        return data

class RolePermissionBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the RolePermission model.
    """
    role_id = serializers.UUIDField(source='role.id', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    permission_id = serializers.UUIDField(source='permission.id', read_only=True)
    permission_name = serializers.CharField(source='permission.name', read_only=True)
    permission_description = serializers.CharField(source='permission.description', read_only=True)
    
    class Meta:
        model = RolePermission
        fields = ['role_id', 'role_name', 'permission_id', 'permission_name', 'permission_description']

class RolePermissionSerializer(serializers.ModelSerializer):
    """
    Serializer for the RolePermission model.
    """
    permission_details = PermissionSerializer(source='permission', read_only=True)
    
    class Meta:
        model = RolePermission
        fields = ['id', 'role', 'permission', 'permission_details']
        read_only_fields = ['id']

    def validate_role(self, value):

        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")

        return value

    def validate_permission(self, value):

        if not Permission.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Permission ID.")

        return value

    def validate(self, data):

        role = data.get('role')
        permission = data.get('permission')
        company = data.get('company')

        if RolePermission.objects.filter(role=role, permission=permission, company=company).exists():
            raise serializers.ValidationError("This permission is already assigned to the role for this company.")
        
        return data


class RolePermissionAssignSerializer(serializers.Serializer):
    """
    Serializer for assigning permissions to a role.
    """
    permission_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True
    )

class RoleCategoryAccessSerializer(serializers.ModelSerializer):
    """
    Serializer for the RoleCategoryAccess model.
    """
    category_name = serializers.CharField(source='category.name', read_only=True)
    parent_id = serializers.UUIDField(source='category.parent_id', read_only=True)
    parent_category_name = serializers.CharField(source='category.parent_category.name', read_only=True)

    class Meta:
        model = RoleCategoryAccess
        fields = ['id', 'role', 'category', 'category_name', 'parent_id', 'parent_category_name']
        read_only_fields = ['id', 'category_name', 'parent_id', 'parent_category_name']


    def validate_role(self, value):

        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")

        return value

    def validate_category(self, value):

        from apps.assets.categories.models import AssetCategory 

        if not AssetCategory.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Category ID.")

        return value


    def validate(self, data):

        role = data.get('role', getattr(self.instance, 'role', None))
        category = data.get('category', getattr(self.instance, 'category', None))
        company = data.get('company', getattr(self.instance, 'company', None))

        if RoleCategoryAccess.objects.filter(role=role, category=category, company=company).exists():
            raise serializers.ValidationError("This Category is already assigned to the role for this company.")
        
        return data



class RoleCategoryAssignSerializer(serializers.Serializer):
    """
    Serializer for assigning categories to a role.
    """
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True
    )

class RoleLocationAccessSerializer(serializers.ModelSerializer):
    """
    Serializer for the RoleLocationAccess model.
    """
    location_name = serializers.CharField(source='location.name', read_only=True)
    parent_id = serializers.UUIDField(source='location.parent_id', read_only=True)
    parent_location_name = serializers.CharField(source='location.parent_location.name', read_only=True)
    
    class Meta:
        model = RoleLocationAccess
        fields = ['id', 'role', 'location', 'location_name', 'parent_id', 'parent_location_name']
        read_only_fields = ['id', 'location_name', 'parent_id', 'parent_location_name']


    def validate_role(self, value):

        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")

        return value

    def validate_location(self, value):

        if not Location.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Location ID.")

        return value

    def validate(self, data):

        role = data.get('role', getattr(self.instance, 'role', None))
        location = data.get('location', getattr(self.instance, 'location', None))
        company = data.get('company', getattr(self.instance, 'company', None))

        if RoleLocationAccess.objects.filter(role=role, location=location, company=company).exists():
            raise serializers.ValidationError("This Location is already assigned to the role for this company.")
        
        return data



class RoleLocationAssignSerializer(serializers.Serializer):
    """
    Serializer for assigning locations to a role.
    """
    location_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True
    )

class RoleStatusVisibilitySerializer(serializers.ModelSerializer):
    """
    Serializer for the RoleStatusVisibility model.
    """
    status_name = serializers.CharField(source='status.name', read_only=True)
    
    class Meta:
        model = RoleStatusVisibility
        fields = ['id', 'role', 'status', 'status_name']
        read_only_fields = ['id', 'status_name']


    def validate_role(self, value):

        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")

        return value

    def validate_status(self, value):

        from apps.master.models import AssetStatus

        if not AssetStatus.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Status ID.")

        return value

    def validate(self, data):
        role = data.get('role', getattr(self.instance, 'role', None))
        status = data.get('status', getattr(self.instance, 'status', None))
        company = data.get('company', getattr(self.instance, 'company', None))

        if RoleStatusVisibility.objects.filter(role=role, status=status, company=company).exists():
            raise serializers.ValidationError("This status is already assigned to the role for this company.")
        
        return data



class RoleStatusAssignSerializer(serializers.Serializer):
    """
    Serializer for assigning statuses to a role.
    """
    status_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True
    )


class RoleDepartmentAccessSerializer(serializers.ModelSerializer):
    """
    Serializer for the RoleDepartmentAccess model.
    """
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = RoleDepartmentAccess
        fields = ['id', 'role', 'department', 'department_name']
        read_only_fields = ['id', 'department_name']

    def validate_role(self, value):
        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")
        return value

    def validate_department(self, value):
        if not Department.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Department ID.")
        return value

    def validate(self, data):
        role = data.get('role', getattr(self.instance, 'role', None))
        department = data.get('department', getattr(self.instance, 'department', None))
        company = data.get('company', getattr(self.instance, 'company', None))

        if RoleDepartmentAccess.objects.filter(role=role, department=department, company=company).exists():
            raise serializers.ValidationError("This Department is already assigned to the role for this company.")

        return data


class RoleDepartmentAssignSerializer(serializers.Serializer):
    """
    Serializer for bulk-assigning departments to a role.
    """
    department_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True
    )


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    """
    Serializer for the UserRoleAssignment model.
    """
    class Meta:
        model = UserRoleAssignment
        fields = ['id', 'user', 'role']
        read_only_fields = ['id']

    def validate_user(self, value):
        """
        Validate that the user exists.
        """

        if not User.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid User ID.")

        return value

    def validate_role(self, value):
        """
        Validate that the role exists.
        """

        if not Role.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid Role ID.")

        return value

class UserRoleAssignRequestSerializer(serializers.Serializer):
    """
    Serializer for assigning a role to a user.
    """
    role_id = serializers.UUIDField(required=True)
    




class UserDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for User model (bulk upload & API use).
    Maps org_id -> company (Excel upload).
    """

    class Meta:
        model = User
        fields = [
            "id",
            "username",          # ✅ Add this
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "position",
            "employee_id",
            "company",            
            "reporting_manager",  
        ]
        extra_kwargs = {
            "username": {"required": True},  
            "email": {"required": True},
            "first_name": {"required": True},
            "last_name": {"required": True},
            "phone_number": {"required": False, "allow_null": True},
            "position": {"required": False, "allow_null": True},
            "employee_id": {"required": False, "allow_null": True},
            "company": {"required": False, "allow_null": True},
            "reporting_manager": {"required": False, "allow_null": True},
        }

    def to_internal_value(self, data):
        """
        Normalize keys, map org_id -> company,
        and ignore unexpected extra fields.
        """
        normalized = {str(k).strip().lower().replace(" ", "_"): v for k, v in data.items()}

        # Map org_id -> company
        if "org_id" in normalized:
            normalized["company"] = normalized.pop("org_id")

        # ✅ Ensure username is passed through
        if "username" in normalized:
            normalized["username"] = str(normalized["username"]).strip()

        allowed = set(self.fields.keys())
        cleaned = {k: v for k, v in normalized.items() if k in allowed}

        for field in ["phone_number", "position", "employee_id"]:
            if field in cleaned and cleaned[field] is None:
                cleaned[field] = ""

        return super().to_internal_value(cleaned)
