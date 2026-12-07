from rest_framework import serializers
from apps.core.utils.mixins import ReadOnlySerializerMixin

from apps.documents.models import (
    Document
)
        

class DocumentSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the Document model.
    """

    # download_sas_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "content_type",
            "object_id",
            "file_type",
            "filename",
            "file_size",
            "checksum_md5",
            "status",
            "created_at",
            "updated_at",
            "uploaded_by",
            # "download_sas_url",
        ]

    # def get_download_sas_url(self, obj:Document):

    #     return obj.get_download_url(expire_seconds=36000)


class DocumentMobileSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the Document model for mobile use cases.
    """

    class Meta:
        model = Document
        fields = [
            "id",
            "filename",
            "file_size",
            "file_type",
            "status",
            "created_at",
            "updated_at",
        ]
