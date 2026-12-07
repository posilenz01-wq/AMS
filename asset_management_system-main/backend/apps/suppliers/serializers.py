from rest_framework import serializers
from apps.users.serializers import UserDropDownSerializer
from apps.suppliers.models import Supplier
from apps.company.models import Company
from apps.core.company_context import get_current_company_id
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin


class SupplierSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Supplier model.
    """

    total_assets = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Supplier
        fields = [
            "id",
            "company",
            "name",
            "comments",
            "total_assets",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
        ]
        read_only_fields = [
            "id",
            "total_assets",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # In bulk create mode, make all fields not required (validation will be handled in validate())
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_total_assets(self, obj):
        """
        Get the total number of assets purchased from this supplier.
        """
        return obj.purchased_assets.count()

    def validate(self, data):
        """
        Validate the supplier data.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        # Extract nested values
        name = data.get("name")

        # Check if name is unique within the company
        if name:
            instance = getattr(self, "instance", None)
            company = data.get("company") or (instance.company if instance else None)
            if company:
                query = Supplier.objects.filter(company=company, name__iexact=name)
                if instance:
                    query = query.exclude(id=instance.id)
                if query.exists():
                    raise serializers.ValidationError({
                        "name": f"Supplier with name '{name}' already exists in this company"
                    })

        return data

    def create(self, validated_data):
        """
        Create and return a new Supplier instance, given the validated data.
        """

        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create supplier instance
        supplier = Supplier.objects.create(**validated_data)

        return supplier

    def update(self, instance, validated_data):
        """
        Update and return an existing Supplier instance, given the validated data.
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
    
class SupplierMobileListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile list: returns only id and name.
    """

    class Meta:
        model = Supplier
        fields = ["id", "name", "comments"]

class SupplierMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """

    class Meta:
        model = Supplier
        fields = ["id", "name"]


class SupplierWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """

    class Meta:
        model = Supplier
        fields = ["id", "name"]
