from rest_framework import serializers
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.users.serializers import UserDropDownSerializer

class AssetFinancialInfoSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetFinancialInfo model.
    """
    class Meta:
        model = AssetFinancialInfo
        fields = [
            "id",
            "asset",
            "depreciation_rate",
            "depreciation_start_date",
            "depreciation_status",
            "expected_date",
            "residual_value",
            "acc_depreciation",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "asset", "created_at", "created_by"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def validate_depreciation_rate(self, value):
        """
        Validate that the depreciation rate is between 0 and 100.
        """
        if not value:
            return value

        value = float(value)

        if (value < 0 or value > 100):
            raise serializers.ValidationError("Depreciation rate must be between 0 and 100.")

        return value
    
    def validate_residual_value(self, value):
        """
        Validate that the residual value is not negative.
        """
        if not value:
            return value

        value = float(value)

        if value < 0:
            raise serializers.ValidationError("Residual value cannot be negative.")
        
        return value
    
    def validate_acc_depreciation(self, value):
        """
        Validate that the accumulated depreciation is not negative.
        """
        if not value:
            return value

        value = float(value)

        # if value < 0:
        #     raise serializers.ValidationError("Accumulated depreciation cannot be negative.")
        
        return value

    def create(self, validated_data):
        """
        Create and return a new AssetFinancialInfo instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["user"]

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Include `asset` from context if passed via .save(asset=...)
        if 'asset' in self.context:
            validated_data["asset"] = self.context["asset"]

        # Create asset financial info instance
        financial_info = AssetFinancialInfo.objects.create(**validated_data)

        return financial_info