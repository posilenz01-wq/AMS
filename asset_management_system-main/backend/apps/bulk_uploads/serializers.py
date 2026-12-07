from rest_framework import serializers
from apps.bulk_uploads.models import BulkUpload  # adjust import based on your app structure
from apps.documents.serializers import DocumentSerializer
from apps.users.serializers import UserDropDownSerializer


class BulkUploadRunsMixin:
    """Mixin for parsing instance.data['runs'][0] fields."""

    def _get_first_run(self, instance):
        runs = instance.data.get("runs", []) if instance.data else []
        return runs[0] if runs else {}

    def get_success_count(self, instance):
        return self._get_first_run(instance).get("success_count", 0)

    def get_failure_count(self, instance):
        return self._get_first_run(instance).get("failure_count", 0)

    def get_total_records(self, instance):
        return self._get_first_run(instance).get("total_records", 0)

    def get_errors(self, instance):
        return self._get_first_run(instance).get("errors", [])

    def get_file_sas_url(self, instance):
        if instance.document:
            return instance.document.get_download_url()
        return None


class BulkUploadSerializer(BulkUploadRunsMixin, serializers.ModelSerializer):
    """
    Serializer for the BulkUpload model.
    """

    document = DocumentSerializer(read_only=True)
    file_sas_url = serializers.SerializerMethodField()
    success_count = serializers.SerializerMethodField()
    failure_count = serializers.SerializerMethodField()
    total_records = serializers.SerializerMethodField()
    errors = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)

    class Meta:
        model = BulkUpload
        fields = [
            "id",
            "file_name",
            "file_path",
            "file_sas_url",
            "entity_type",
            "status",
            "company",
            "success_count",
            "failure_count",
            "total_records",
            "errors",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "document"  # Include the related document serializer
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class BulkUploadListSerializer(BulkUploadRunsMixin, serializers.ModelSerializer):
    """
    Serializer for listing BulkUpload instances with fewer fields for performance optimization.
    """

    file_sas_url = serializers.SerializerMethodField()
    success_count = serializers.SerializerMethodField()
    failure_count = serializers.SerializerMethodField()
    total_records = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)

    class Meta:
        model = BulkUpload
        fields = [
            "id",
            "file_name",
            "file_path",
            "file_sas_url",
            "entity_type",
            "status",
            "company",
            "success_count",
            "failure_count",
            "total_records",
            "created_by",
            "created_by_detail",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
