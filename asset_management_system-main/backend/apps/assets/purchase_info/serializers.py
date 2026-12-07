from rest_framework import serializers
from apps.assets.purchase_info.models import AssetPurchaseInfo
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.users.serializers import UserDropDownSerializer

class AssetPurchaseInfoSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetPurchaseInfo model.
    """
    vendor_detail = serializers.SerializerMethodField()
    
    class Meta:
        model = AssetPurchaseInfo
        fields = [
            "id",
            "asset",
            "vendor",
            "vendor_detail",
            "invoice_date",
            "invoice_number",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "asset", "created_at", "created_by"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_vendor_detail(self, obj):
        """
        Get detailed information about the vendor.
        """
        if obj.vendor:
            return {
                "id": str(obj.vendor.id),
                "name": obj.vendor.name,
            }
        return None

    def create(self, validated_data):
        """
        Create and return a new AssetPurchaseInfo instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["user"]

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Include `asset` from context if passed via .save(asset=...)
        if 'asset' in self.context:
            validated_data["asset"] = self.context["asset"]

        # Create asset purchase info instance
        purchase_info = AssetPurchaseInfo.objects.create(**validated_data)

        return purchase_info