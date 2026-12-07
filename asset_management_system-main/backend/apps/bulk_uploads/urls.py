
from django.urls import path
from apps.bulk_uploads.views import (
    GenericBulkUploadParseAPIView,
    BulkUploadListAPIView,
    BulkUploadDetailAPIView,
    TemplateDownloadAPIView,
    GenericBulkEntityFileUploadAPIView,
    GenericBulkUpdateParseAPIView,
    UpdateTemplateDownloadAPIView,
    AssetImageMappingTemplateDownloadAPIView,
    GenericBulkMultiValueUpdateParseAPIView,
    MultiValueUpdateTemplateDownloadAPIView,
)

urlpatterns = [
    # ── Create ──────────────────────────────────────────────────────────────────
    path("bulk-uploads/bulk-upload-parse/", GenericBulkUploadParseAPIView.as_view(), name="bulk-upload-parse"),
    path("bulk-uploads/uploads/", BulkUploadListAPIView.as_view(), name="bulk-upload-list"),
    path("bulk-uploads/uploads/<uuid:pk>/", BulkUploadDetailAPIView.as_view(), name="bulk-upload-detail"),
    path("templates/<str:entity_type>/download/", TemplateDownloadAPIView.as_view(), name="download-template"),
    path("bulk-uploads/generic-entity-file-upload/", GenericBulkEntityFileUploadAPIView.as_view(), name="generic-bulk-entity-file-upload"),

    # ── Update ──────────────────────────────────────────────────────────────────
    path("bulk-uploads/bulk-update-parse/", GenericBulkUpdateParseAPIView.as_view(), name="bulk-update-parse"),
    path("templates/<str:entity_type>/update/download/", UpdateTemplateDownloadAPIView.as_view(), name="download-update-template"),

    # ── Multi-Value Update (Asset & Location only) ───────────────────────────────
    path("bulk-uploads/bulk-multi-value-update-parse/", GenericBulkMultiValueUpdateParseAPIView.as_view(), name="bulk-multi-value-update-parse"),
    path("templates/<str:entity_type>/multi-value/download/", MultiValueUpdateTemplateDownloadAPIView.as_view(), name="download-multi-value-template"),

    # ── Asset Image Mapping Template ─────────────────────────────────────────────
    path("templates/asset_images/mapping/download/", AssetImageMappingTemplateDownloadAPIView.as_view(), name="asset-image-mapping-template"),
]
