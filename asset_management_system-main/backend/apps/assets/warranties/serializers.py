from rest_framework import serializers
from apps.assets.warranties.models import AssetWarranty
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin

class AssetWarrantySerializer(BulkCreateModeMixin, GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetWarranty model.
    """
    warranty_vendor_detail = serializers.SerializerMethodField()
    amc_vendor_detail = serializers.SerializerMethodField()

    class Meta:
        model = AssetWarranty
        fields = [
            "id",
            "asset",
            "warranty_from",
            "warranty_to",
            "warranty_vendor",
            "warranty_vendor_detail",
            "amc_vendor",
            "amc_vendor_detail",
            "insurance_start_date",
            "insurance_end_date",
            "amc_start_date",
            "amc_end_date",
            "created_at",
            "created_by",
            "document_ids",
            "documents_detail",
        ]
        read_only_fields = ["id", "asset", "created_at", "created_by"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_warranty_vendor_detail(self, obj):
        """
        Get detailed information about the warranty vendor.
        """
        if obj.warranty_vendor:
            return {
                "id": str(obj.warranty_vendor.id),
                "name": obj.warranty_vendor.name,
            }
        return None

    def get_amc_vendor_detail(self, obj):
        """
        Get detailed information about the AMC vendor.
        """
        if obj.amc_vendor:
            return {
                "id": str(obj.amc_vendor.id),
                "name": obj.amc_vendor.name,
            }
        return None

    def create(self, validated_data):
        """
        Create and return a new AssetWarranty instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["user"]

        # Handle the documents
        document_ids = validated_data.pop("document_ids", None)

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Include `asset` from context if passed via .save(asset=...)
        if 'asset' in self.context:
            validated_data["asset"] = self.context["asset"]

        # Create asset warranty instance
        warranty = AssetWarranty.objects.create(**validated_data)

        self._handle_documents(warranty, document_ids)

        return warranty
    

class AssetWarrantyListSerializer(ReadOnlySerializerMixin, AssetWarrantySerializer):
    """
    Read-only serializer for listing AssetWarranty instances.
    Inherits from AssetWarrantySerializer but is intended for read-only operations.
    """
    class Meta(AssetWarrantySerializer.Meta):
        
        fields = [
            "id",
            "asset",
            "warranty_from",
            "warranty_to",
            "warranty_vendor",
            "warranty_vendor_detail",
            "amc_vendor",
            "amc_vendor_detail",
            "insurance_start_date",
            "insurance_end_date",
            "amc_start_date",
            "amc_end_date",
            "created_at",
            "created_by",
        ]
