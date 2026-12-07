"""
Serializers for asset disposals.
"""

from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.core.utils.mixins import ReadOnlySerializerMixin

from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail
from apps.assets.serializers import AssetListSerializer, AssetMobileListSerializer, AssetBasicInfoSerializer
from apps.users.serializers import UserDropDownSerializer
from apps.permits.serializers import PermitSerializer, PermitMobileSerializer
from apps.workflows.api.serializers.workflow_transaction_serializers import WorkflowTransactionDetailSerializer, WorkflowTransactionBasicInfoSerializer
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin


class AssetDisposalRequestDetailBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    asset_detail = AssetBasicInfoSerializer(source="asset", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)

    class Meta:
        model = AssetDisposalRequestDetail
        fields = [
            'id', 
            'asset_disposal_request',
            'asset',
            'asset_detail',
            'disposal_date',
            'sold_value', 
            'calculated_depreciation_value',
            'reason',
            'reason_display',
            'comments',
        ] 

class AssetDisposalRequestDetailSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for asset disposal request details.
    """
    asset_detail = AssetListSerializer(source="asset", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    
    class Meta:
        model = AssetDisposalRequestDetail
        fields = [
            'id', 
            'asset_disposal_request',
            'asset',
            'asset_detail',
            'disposal_date',
            'sold_value', 
            'calculated_depreciation_value',
            'reason',
            'reason_display',
            'comments',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail'  # from GenericDocumentSerializerMixin
        ]    

    def validate_disposal_date(self, value):
        """
        Validate the disposal date.
        """
        import datetime
        if value and value < datetime.date.today():
            raise serializers.ValidationError(_("Disposal date cannot be in the past."))
        return value

    def validate_calculated_depreciation_value(self, value):
        """
        Validate the calculated depreciation value.
        """
        if value is not None and value < 0:
            raise serializers.ValidationError(_("Calculated depreciation value cannot be negative."))
        return value

    def validate_sold_value(self, value):
        """
        Validate the sold value.
        """
        if value is not None and value < 0:
            raise serializers.ValidationError(_("Sold value cannot be negative."))
        return value

class AssetDisposalRequestMobileDetailSerializer(AssetDisposalRequestDetailSerializer):
    """
    Mobile-optimized serializer for asset disposal request details.
    """
    asset_detail = AssetMobileListSerializer(source="asset", read_only=True)

    class Meta(AssetDisposalRequestDetailSerializer.Meta):
        fields = [
            'id',
            'asset',
            'asset_detail',
            'disposal_date',
            'sold_value',
            'calculated_depreciation_value',
            'reason',
            'reason_display',
            'comments',
            'document_ids',
            'documents_detail',
        ]


class AssetDisposalRequestBasicInfoSerializer(serializers.ModelSerializer):
    """
    Serializer for asset disposal requests.
    """

    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    workflow_instance_detail = WorkflowTransactionDetailSerializer(source="workflow_instance", read_only=True)
    
    class Meta:
        model = AssetDisposalRequest
        fields = [
            'id', 
            'status', 
            'status_display',
            'workflow_instance',
            'workflow_instance_detail',
            'created_by', 
            'created_by_detail', 
            'created_at', 
            'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'status_display']


class AssetDisposalRequestSerializer(CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for asset disposal requests.
    """

    details = AssetDisposalRequestDetailSerializer(many=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    workflow_instance_detail = WorkflowTransactionDetailSerializer(source="workflow_instance", read_only=True)
    permit_detail = PermitSerializer(source="permit", read_only=True)
    
    class Meta:
        model = AssetDisposalRequest
        fields = [
            'id', 
            'details', 
            'status', 
            'status_display',
            'workflow_instance',
            'workflow_instance_detail',
            'permit_detail',
            'created_by', 
            'created_by_detail', 
            'created_at', 
            'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'status_display']

    def validate_details(self, value):
        """
        Nested validation for each disposal detail.
        """
        if not value:
            raise serializers.ValidationError("At least one disposal detail is required.")

        asset_ids = [d.get("asset").id for d in value]
        from apps.assets.models import Asset

        # Check that all assets exist
        existing_assets = Asset.objects.filter(id__in=asset_ids).values_list("id", flat=True)
        missing_assets = set(asset_ids) - set(existing_assets)
        if missing_assets:
            raise serializers.ValidationError(f"The following assets do not exist: {list(missing_assets)}")

        # Optional: check for duplicates in the payload
        if len(asset_ids) != len(set(asset_ids)):
            raise serializers.ValidationError("Duplicate assets found in disposal details.")

        return value

    def create(self, validated_data):
        details_data = validated_data.pop("details", [])
        request = self.context.get('request')
        user = self.context.get('user') or (request.user if request else None)
        validated_data["created_by"] = user

        disposal_request = AssetDisposalRequest.objects.create(
            **validated_data
        )

        for detail in details_data:
            #  Handle the document attachments for each detail
            detail_doc_ids = detail.pop("document_ids", None)

            detail["asset_disposal_request"] = disposal_request
            disposal_detail = AssetDisposalRequestDetail.objects.create(
                **detail
            )

            GenericDocumentSerializerMixin.handle_documents_for_instance(
                disposal_detail, detail_doc_ids                
            )
            
            # Calculate and update the depreciation value
            from apps.assets.disposals.services.depreciation_service import DisposalDepreciationService
            DisposalDepreciationService.update_disposal_depreciation_value(disposal_detail)

        return disposal_request

    def update(self, instance, validated_data):
        details_data = validated_data.pop("details", None)

        # Update parent fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if details_data is not None:
            existing_ids = [d.id for d in instance.disposal_request.all()]
            sent_ids = [d.get("id") for d in details_data if d.get("id")]

            # Delete removed details
            for detail_id in set(existing_ids) - set(sent_ids):
                AssetDisposalRequestDetail.objects.filter(
                    id=detail_id, asset_disposal_request=instance
                ).delete()

            # Update or create details
            for detail in details_data:
                detail_doc_ids = detail.get("document_ids", None)
                detail_id = detail.get("id")
                if detail_id and detail_id in existing_ids:
                    obj = AssetDisposalRequestDetail.objects.get(id=detail_id)
                    for attr, value in detail.items():
                        setattr(obj, attr, value)
                    obj.save()

                    GenericDocumentSerializerMixin.handle_documents_for_instance(
                        obj, detail_doc_ids                
                    )
                    
                    # Update the depreciation value if disposal date changed
                    from apps.assets.disposals.services.depreciation_service import DisposalDepreciationService
                    DisposalDepreciationService.update_disposal_depreciation_value(obj)
                else:
                    disposal_detail = AssetDisposalRequestDetail.objects.create(
                        asset_disposal_request=instance, **detail
                    )

                    GenericDocumentSerializerMixin.handle_documents_for_instance(
                        disposal_detail, detail_doc_ids                
                    )
                    
                    # Calculate and update the depreciation value
                    from apps.assets.disposals.services.depreciation_service import DisposalDepreciationService
                    DisposalDepreciationService.update_disposal_depreciation_value(disposal_detail)

        return instance

class AssetDisposalRequestBaseSerializer(serializers.ModelSerializer):

    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    workflow_instance_detail = WorkflowTransactionBasicInfoSerializer(source="workflow_instance", read_only=True)

    class Meta:
        model = AssetDisposalRequest
        fields = [
            'id', 
            'status', 
            'status_display',
            'workflow_instance',
            'workflow_instance_detail',
            'created_by', 
            'created_by_detail', 
            'created_at', 
            'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'status_display']

class AssetDisposalRequestListSerializer(AssetDisposalRequestBaseSerializer):

    details = AssetDisposalRequestDetailBasicInfoSerializer(many=True)

    class Meta(AssetDisposalRequestBaseSerializer.Meta):
        fields = AssetDisposalRequestBaseSerializer.Meta.fields + ['details']
    

class AssetDisposalListSerializer(serializers.ModelSerializer):

    asset_disposal_request_detail = AssetDisposalRequestBaseSerializer(source="asset_disposal_request", read_only=True)
    asset_detail = AssetListSerializer(source="asset", read_only=True)

    class Meta:
        model = AssetDisposalRequestDetail

        fields = [
            "asset_disposal_request",
            "asset_disposal_request_detail",
            "asset",
            "asset_detail",
            "disposal_date",
            "sold_value",
            "calculated_depreciation_value",
            "reason",
            "comments"
         ]



class AssetDisposalRequestMobileSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    details = AssetDisposalRequestMobileDetailSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    permit_detail = PermitMobileSerializer(source="permit", read_only=True)

    class Meta:
        model = AssetDisposalRequest
        fields = [
            'id',
            'details',
            'status',
            'status_display',
            'permit_detail',
            'created_by',
            'created_by_detail',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'status_display']


class AssetDisposalRequestMobileListSerializer(AssetDisposalRequestMobileSerializer):
    class Meta(AssetDisposalRequestMobileSerializer.Meta):
        fields = [
            'id',
            'status',
            'status_display',
            'permit_detail',
            'created_by',
            'created_by_detail',
            'created_at',
            'updated_at'
        ]


class AssetDisposalDataReportSerializer(serializers.ModelSerializer):
    """
    Serializer for Asset Disposal Data Report.
    Maps AssetDisposalRequestDetail to the required report column structure.
    """
    sno = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    asset_name = serializers.CharField(source='asset.asset_name', read_only=True)
    asset_category = serializers.SerializerMethodField()
    asset_location = serializers.SerializerMethodField()
    asset_department = serializers.SerializerMethodField()
    disposal_requestor = serializers.SerializerMethodField()
    purchase_value = serializers.DecimalField(source='asset.purchase_value', max_digits=15, decimal_places=2, read_only=True)
    sold_value = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    accumulative_depreciation_value = serializers.DecimalField(source='calculated_depreciation_value', max_digits=15, decimal_places=2, read_only=True)
    difference = serializers.SerializerMethodField()
    date_of_disposal = serializers.DateField(source='disposal_date', read_only=True)
    comments = serializers.CharField( read_only=True)

    class Meta:
        model = AssetDisposalRequestDetail
        fields = [
            'sno',
            'asset_tag',
            'asset_name',
            'asset_category',
            'asset_location',
            'asset_department',
            'disposal_requestor',
            'purchase_value',
            'sold_value',
            'accumulative_depreciation_value',
            'difference',
            'date_of_disposal',
            'comments'
        ]

    def get_sno(self, obj):
        """
        Generate sequential serial number for the report.
        """
        # Get the index from context if available, otherwise use the object id
        return obj.sno

    def get_asset_category(self, obj):
        """
        Get asset category name, handling null values.
        """
        if obj.asset and obj.asset.asset_category:
            return obj.asset.asset_category.name
        return None

    def get_asset_location(self, obj):
        """
        Get asset location name, handling null values.
        """
        if obj.asset and obj.asset.location:
            return obj.asset.location.name
        return None

    def get_asset_department(self, obj):
        """
        Get asset department name, handling null values.
        """
        if obj.asset and obj.asset.department:
            return obj.asset.department.name
        return None

    def get_disposal_requestor(self, obj):
        """
        Get disposal requestor username, handling null values.
        """
        if obj.asset_disposal_request and obj.asset_disposal_request.created_by:
            return obj.asset_disposal_request.created_by.username
        return None

    def get_difference(self, obj):
        """
        Calculate the difference between calculated depreciation value and sold value.
        """
        if obj.calculated_depreciation_value is not None and obj.sold_value is not None:
            return obj.calculated_depreciation_value - obj.sold_value
        return None
