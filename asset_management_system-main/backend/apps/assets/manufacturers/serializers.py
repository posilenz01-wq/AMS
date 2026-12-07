from rest_framework import serializers
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from apps.assets.manufacturers.models import Manufacturer
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.users.serializers import UserDropDownSerializer

class ManufacturerSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Manufacturer model.
    """

    contact_phone_detail = serializers.JSONField(source="get_contact_phone_data", read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Manufacturer
        fields = [
            "id",
            "company",
            "name",
            "description",
            "website",
            "contact_email",
            "contact_phone",
            "contact_phone_detail",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def validate_website(self, value):
        """
        Validate website URL format.
        """
        if value:
            validator = URLValidator()
            try:
                validator(value)
            except ValidationError:
                raise serializers.ValidationError("Enter a valid URL.")
        return value

    def create(self, validated_data):
        """
        Create and return a new Manufacturer instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create manufacturer instance
        manufacturer = Manufacturer.objects.create(**validated_data)

        return manufacturer

    def update(self, instance, validated_data):
        """
        Update and return an existing Manufacturer instance, given the validated data.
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
    
class ManufacturerMobileListSerializer(ManufacturerSerializer):

    class Meta(ManufacturerSerializer.Meta):
        fields = [
            'id',
            'name'
        ]


class ManufacturerMobileDropdownSerializer(ManufacturerSerializer):

    class Meta(ManufacturerSerializer.Meta):
        fields = [
            'id',
            'name'
        ]

class ManufacturerWebDropdownSerializer(ManufacturerSerializer):

    class Meta(ManufacturerSerializer.Meta):
        fields = [
            'id',
            'name'
        ]