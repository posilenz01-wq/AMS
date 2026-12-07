from rest_framework import serializers

from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.company.models import (
    Company,
    Department,
    AssetIDConfiguration,
    CompanyProfile
)



class CompanyProfileSerializer(serializers.ModelSerializer):

    currency = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CompanyProfile
        fields = [
            "id",
            "company",
            "logo",
            "currency_code",
            "currency",
            ]

        read_only_fields = ["id", "company"]

    def validate_company(self, value):
        
        if not value:
            raise serializers.ValidationError("Company is required.")

        if not Company.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Invalid company.")
        return value

    
    def get_currency(self, obj):
        from babel.numbers import get_currency_name, get_currency_symbol

        if obj.currency_code:
            symbol = get_currency_symbol(obj.currency_code, locale='en_US')
            name = get_currency_name(obj.currency_code, locale='en_US')
            return {
                "code": obj.currency_code,
                "name": name,
                "symbol": symbol
            }
        
        return None

    def update(self, instance, validated_data):

        if not instance:
            instance = CompanyProfile(**validated_data)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance

    def create(self, validated_data):
        return super().create(validated_data)


class CompanyBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Basic Serializer for the Company model, used for nested representations.
    """

    user_count = serializers.SerializerMethodField(read_only=True)
    profile = CompanyProfileSerializer(read_only=True)
    feature_flags = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Company
        fields = ["id", "name", "description", "sso_enabled", "user_count", "profile", "feature_flags"]

    def get_user_count(self, obj):

        return obj.users.count()

    def get_feature_flags(self, obj):
        """
        feature_flags lives only on the org's ClientOrganization record (control
        plane), not on this Company row — resolved live via a same-PK lookup.
        See apps.multi_tenancy.helper.get_org_feature_flags for why this is safe
        to call from tenant DB context.
        """
        from apps.multi_tenancy.helper import get_org_feature_flags

        return get_org_feature_flags(obj)

class CompanySerializer(serializers.ModelSerializer):
    """
    Serializer for the Company model.
    """

    parent_company_detail = serializers.SerializerMethodField()
    child_count = serializers.SerializerMethodField()
    user_count = serializers.SerializerMethodField(read_only=True)
    profile = CompanyProfileSerializer(read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "description",
            "parent_company",
            "parent_company_detail",
            "sso_enabled",
            "organization_id",
            "is_active",
            "created_at",
            "updated_at",
            "child_count",
            "user_count",
            "profile"
        ]
        read_only_fields = ["id", "created_at", "updated_at", "child_count"]

    def get_user_count(self, obj):
        
        return obj.users.count()

    def get_parent_company_detail(self, obj):
        """
        Get the parent company details.
        """
        if obj.parent_company:
            return {"id": str(obj.parent_company.id), "name": obj.parent_company.name}
        return None

    def get_child_count(self, obj):
        """
        Get the count of child companies.
        """
        return obj.child_companies.count()

    def validate(self, data):
        """
        Validate the company data.
        """
        # Check for circular reference when updating
        instance = getattr(self, "instance", None)
        parent_company = data.get("parent_company")

        if parent_company:
            # Cannot set self as parent
            if instance and instance.id == parent_company.id:
                raise serializers.ValidationError("Company cannot be its own parent")

            # Check for circular reference in hierarchy
            if instance:
                # Get all child companies
                child_companies = self._get_all_child_companies(instance)
                if parent_company.id in [child.id for child in child_companies]:
                    raise serializers.ValidationError(
                        "Circular reference detected in company hierarchy"
                    )

        return data

    def _get_all_child_companies(self, company):
        """
        Recursively get all child companies.
        """
        result = []
        children = company.child_companies.all()

        for child in children:
            result.append(child)
            result.extend(self._get_all_child_companies(child))

        return result

    def create(self, validated_data):
        """
        Create and return a new Company instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create company instance
        company = Company.objects.create(**validated_data)

        return company

    def update(self, instance, validated_data):
        """
        Update and return an existing Company instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance


class DepartmentBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Basic Serializer for the Department model, used for nested representations.
    """

    class Meta:
        model = Department
        fields = ["id", "name", "description","department_code"]

class DepartmentSerializer(serializers.ModelSerializer):
    """
    Serializer for the Department model.
    """

    from apps.users.serializers import UserDropDownSerializer
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Department
        fields = [
            "id",
            "company",
            "department_code",
            "name",
            "description",
            "is_deleted",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "name": {"required": True},
            "department_code": {"required": False, "allow_blank": True, "allow_null": True},
        }

    def validate_department_code(self, value):
        """
        Validate that the department code is unique within the same company, not empty, and contains only alphabets.
        """
        if not value or not str(value).strip():
            return None

        if not str(value).isalpha():
            raise serializers.ValidationError("Department code must contain only alphabets.")

        instance = getattr(self, "instance", None)
        query = Department.objects.filter(department_code=value, is_deleted=False)
        if instance:
            query = query.exclude(id=instance.id)
        if query.exists():
            raise serializers.ValidationError(
                f"Department with code '{value}' already exists in this company"
            )

        return value

    def create(self, validated_data):
        """
        Create and return a new Department instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """
        Update and return an existing Department instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user
        return super().update(instance, validated_data)

class DepartmentMobileListSerializer(DepartmentSerializer):
    class Meta(DepartmentSerializer.Meta):
        fields = [
            "id",
            "name",
            "department_code",
            "description",
        ]

class DepartmentMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """

    class Meta:
        model = Department
        fields = ["id", "name", "department_code"]


class DepartmentWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """

    class Meta:
        model = Department
        fields = ["id", "name"]

class AssetIDConfigurationSerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetIDConfiguration model.
    """

    class Meta:
        model = AssetIDConfiguration
        fields = [
            "id",
            "company",
            "use_category",
            "use_serial_no",
            "use_timestamp",
            "use_2_digit_year",
            "use_4_digit_year",
            "use_num_month",
            "use_char_month",
            "length_of_category",
            "length_of_serial_no",
            "length_of_char_month",
            "total_length",
            "is_active",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new AssetIDConfiguration instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create asset id configuration instance
        configuration = AssetIDConfiguration.objects.create(**validated_data)

        return configuration

