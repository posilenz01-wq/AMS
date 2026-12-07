import logging
from apps.multi_tenancy import transaction
from django.contrib.auth import get_user_model
from rest_framework import generics, status, fields, relations, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser
from django_filters.rest_framework import DjangoFilterBackend
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

# from rest_framework import fields
# App imports
from apps.bulk_uploads.models import BulkUpload
from apps.bulk_uploads.tasks import process_bulk_upload_task, process_entity_bulk_file_upload_task, process_bulk_update_task, process_asset_image_mapping_upload_task, process_bulk_multi_value_update_task
from apps.bulk_uploads.serializers import BulkUploadListSerializer, BulkUploadSerializer
from apps.workflows.enums import EventType
from apps.workflows.models import WorkflowTemplate

# Utility imports
from apps.core.company_context import get_current_company_id
from apps.core.enums import DropdownFields, ExcludeFields
from apps.core.permissions.role_permissions import HasBulkUploadPermission, DenyApplicationAccess
from rest_framework.parsers import MultiPartParser, FormParser
from apps.documents.models import Document
from apps.core.pagination import StandardResultsSetPagination
from apps.bulk_uploads.permissions import (
    HasAssetBUPermission,
    HasLocationBUPermission,
    HasDepartmentBUPermission,
    HasAssetCategoryBUPermission,
    HasSiteBUPermission,
    HasUserBUPermission,
    HasSupplierBUPermission,
    HasManufacturerBUPermission,
    HasModelBUPermission,
    HasAssetStatusBUPermission,
    HasAssetConditionBUPermission,
    HasAssetBUReadPermission,
    HasLocationBUReadPermission,
    HasDepartmentBUReadPermission,
    HasAssetCategoryBUReadPermission,
    HasSiteBUReadPermission,
    HasUserBUReadPermission,
    HasSupplierBUReadPermission,
    HasManufacturerBUReadPermission,
    HasModelBUReadPermission,
    HasAssetStatusBUReadPermission,
    HasAssetConditionBUReadPermission,
    HasAssetBUUpdatePermission,
    HasLocationBUUpdatePermission,
    HasDepartmentBUUpdatePermission,
    HasAssetCategoryBUUpdatePermission,
    HasSiteBUUpdatePermission,
    HasUserBUUpdatePermission,
    HasSupplierBUUpdatePermission,
    HasManufacturerBUUpdatePermission,
    HasModelBUUpdatePermission,
    HasAssetStatusBUUpdatePermission,
    HasAssetConditionBUUpdatePermission,
    HasReaderBUPermission,
    HasReaderBUReadPermission,
    HasReaderBUUpdatePermission,
    HasVehicleBUPermission,
    HasVehicleBUReadPermission,
    HasVehicleBUUpdatePermission,
)

from apps.company.models import Department, Company
from apps.assets.categories.models import AssetCategory
from apps.master.models import Location, Site, Model, AssetStatus, AssetCondition
from apps.assets.models import Asset
from apps.assets.manufacturers.models import Manufacturer
from apps.suppliers.models import Supplier
from apps.rfid.models import Reader, Vehicle

from apps.bulk_uploads.services import (
    generate_bulk_upload_template,
    generate_bulk_update_template,
    generate_asset_image_mapping_template,
    generate_multi_value_update_template,
    _get_multi_choice_field_defs,
)

User = get_user_model()
logger = logging.getLogger(__name__)

BU_MODEL_MAP = {
    "department": Department,
    "company": Company,
    "asset_category": AssetCategory,
    "location": Location,
    "site": Site,
    "asset": Asset,
    "user": User,
    "supplier": Supplier,
    "manufacturer": Manufacturer,
    "model": Model,
    "asset_status": AssetStatus,
    "asset_condition": AssetCondition,
    "reader": Reader,
    "vehicle": Vehicle,
}

# Deliberately separate, static allow-list for the Multi-Value Update mode —
# only Custom-Field-enabled entities that also ship a bulk-upload flow.
# Not derived from CUSTOM_FIELD_ENABLED: other models carry that flag too
# (e.g. AssetCategory) but must stay out of scope for this feature.
MULTI_VALUE_BU_MODEL_MAP = {
    "asset": Asset,
    "location": Location,
}

PERMISSION_MAP = {
    "department": HasDepartmentBUPermission,
    "asset_category": HasAssetCategoryBUPermission,
    "location": HasLocationBUPermission,
    "site": HasSiteBUPermission,
    "asset": HasAssetBUPermission,
    "user": HasUserBUPermission,
    "supplier": HasSupplierBUPermission,
    "manufacturer": HasManufacturerBUPermission,
    "model": HasModelBUPermission,
    "asset_status": HasAssetStatusBUPermission,
    "asset_condition": HasAssetConditionBUPermission,
    "asset_images": HasAssetBUPermission,
    "reader": HasReaderBUPermission,
    "vehicle": HasVehicleBUPermission,
}

READ_PERMISSION_MAP = {
    "department": HasDepartmentBUReadPermission,
    "asset_category": HasAssetCategoryBUReadPermission,
    "location": HasLocationBUReadPermission,
    "site": HasSiteBUReadPermission,
    "asset": HasAssetBUReadPermission,
    "user": HasUserBUReadPermission,
    "supplier": HasSupplierBUReadPermission,
    "manufacturer": HasManufacturerBUReadPermission,
    "model": HasModelBUReadPermission,
    "asset_status": HasAssetStatusBUReadPermission,
    "asset_condition": HasAssetConditionBUReadPermission,
    "asset_images": HasAssetBUReadPermission,
    "reader": HasReaderBUReadPermission,
    "vehicle": HasVehicleBUReadPermission,
}

UPDATE_PERMISSION_MAP = {
    "department": HasDepartmentBUUpdatePermission,
    "asset_category": HasAssetCategoryBUUpdatePermission,
    "location": HasLocationBUUpdatePermission,
    "site": HasSiteBUUpdatePermission,
    "asset": HasAssetBUUpdatePermission,
    "user": HasUserBUUpdatePermission,
    "supplier": HasSupplierBUUpdatePermission,
    "manufacturer": HasManufacturerBUUpdatePermission,
    "model": HasModelBUUpdatePermission,
    "asset_status": HasAssetStatusBUUpdatePermission,
    "asset_condition": HasAssetConditionBUUpdatePermission,
    "reader": HasReaderBUUpdatePermission,
    "vehicle": HasVehicleBUUpdatePermission,
}

CHUNK_SIZE = 500
# -------------------- BULK UPLOAD APIs -------------------- #
class GenericBulkUploadParseAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        upload_type = self.request.data.get("upload_type")
        if upload_type:
            permission_class = PERMISSION_MAP.get(upload_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def post(self, request, *args, **kwargs):
        # upload = request.FILES.get("file")
        
        upload: Document = request.TENANT_DOCUMENTS.get('file') # instance or None
        upload_type = request.data.get("upload_type")
        company_id = get_current_company_id()

        if not upload or not upload_type or not company_id:
            return Response(
                {"error": "Missing required fields (file, upload_type, company)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_size = upload.file_size if upload else 0

        # 🔹 File-size validation (50 GB limit) – keep this
        MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024 * 1024  # 50 GB
        if file_size > MAX_FILE_SIZE_BYTES:
            size_gb = round(file_size / (1024 ** 3), 2)
            allowed_gb = round(MAX_FILE_SIZE_BYTES / (1024 ** 3))
            return Response(
                {
                    "error": f"File too large: {size_gb} GB. "
                             f"Maximum allowed size is {allowed_gb} GB."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        try:
            
            # Lookup workflow template
            with transaction.atomic():

                bulk_upload = BulkUpload.objects.create(
                    file_name=upload.filename,
                    file_path=upload.file_path,
                    document = upload,
                    entity_type=upload_type,
                    status=BulkUpload.Status.PENDING,
                    created_by=request.user,
                    updated_by=request.user,
                )

            bulk_upload_id = str(bulk_upload.id)
            
            # Trigger Celery task to process the file
            task = process_bulk_upload_task.delay(
                company_id=company_id,
                upload_type=upload_type,
                document_id=str(upload.id),
                user_id=str(request.user.id),
                bulk_upload_id=bulk_upload_id,
                batch_size=500
            )
            return Response(
                {
                    "status": "processing",
                    "bulk_upload_id": bulk_upload_id,
                    "task_id": task.id,
                    "workflow_attached": False,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except Exception as e:
            logger.exception(f"Error during bulk upload: {e}")
            return Response(
                {"status": "error", "errors": "Internal server error during file processing."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class GenericBulkEntityFileUploadAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasAssetBUPermission]

    def get_permissions(self):
        upload_type = self.request.data.get("upload_type")
        if upload_type:
            permission_class = PERMISSION_MAP.get(upload_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def post(self, request, *args, **kwargs):

        upload_type = request.data.get("upload_type")
        company_id = get_current_company_id()

        if not upload_type:
            return Response(
                {"error": "Missing required field: upload_type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not company_id:
            return Response(
                {"error": "No Tenant context found. Please authenticate this request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        MAX_FILE_SIZE_BYTES = 1 * 1024 * 1024 * 1024  # 1 GB

        if upload_type == "asset_images":
            # Two-file flow: zip_file (images ZIP) + mapping_file (Excel mapping)
            zip_upload: Document = request.TENANT_DOCUMENTS.get("zip_file")
            mapping_upload: Document = request.TENANT_DOCUMENTS.get("mapping_file")

            if not zip_upload or not mapping_upload:
                return Response(
                    {"error": "Missing required fields (zip_file, mapping_file, upload_type)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            for doc, label in ((zip_upload, "zip_file"), (mapping_upload, "mapping_file")):
                file_size = doc.file_size or 0
                if file_size > MAX_FILE_SIZE_BYTES:
                    size_gb = round(file_size / (1024 ** 3), 2)
                    return Response(
                        {"error": f"{label} too large: {size_gb} GB. Maximum allowed is 1 GB."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            try:
                with transaction.atomic():

                    bulk_upload = BulkUpload.objects.create(
                        file_name=mapping_upload.filename,
                        file_path=mapping_upload.file_path,
                        document=mapping_upload,
                        zip_document=zip_upload,
                        entity_type=upload_type,
                        status=BulkUpload.Status.PENDING,
                        created_by=request.user,
                        updated_by=request.user,
                    )

                bulk_upload_id = str(bulk_upload.id)

                process_asset_image_mapping_upload_task.delay(
                    company_id,
                    upload_type,
                    str(mapping_upload.id),
                    str(zip_upload.id),
                    bulk_upload_id,
                )

                return Response(
                    {
                        "status": "processing",
                        "bulk_upload_id": bulk_upload_id,
                        "workflow_attached": False,
                    },
                    status=status.HTTP_202_ACCEPTED,
                )

            except Exception as e:
                logger.exception(f"Error during asset image bulk upload: {e}")
                return Response(
                    {"status": "error", "errors": "Internal server error during file processing."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        else:
            # Legacy single-file flow for other entity types
            upload: Document = request.TENANT_DOCUMENTS.get("file")

            if not upload:
                return Response(
                    {"error": "Missing required fields (file, upload_type)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            file_size = upload.file_size or 0
            if file_size > MAX_FILE_SIZE_BYTES:
                size_gb = round(file_size / (1024 ** 3), 2)
                return Response(
                    {
                        "error": f"File too large: {size_gb} GB. "
                                 f"Maximum allowed size is 1 GB."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                with transaction.atomic():
                    
                    bulk_upload = BulkUpload.objects.create(
                        file_name=upload.filename,
                        file_path=upload.file_path,
                        document=upload,
                        entity_type=upload_type,
                        status=BulkUpload.Status.PENDING,
                        created_by=request.user,
                        updated_by=request.user,
                    )

                bulk_upload_id = str(bulk_upload.id)

                process_entity_bulk_file_upload_task.delay(company_id, upload_type, str(upload.id), bulk_upload_id)

                return Response(
                    {
                        "status": "processing",
                        "bulk_upload_id": bulk_upload_id,
                        "workflow_attached": False,
                    },
                    status=status.HTTP_202_ACCEPTED,
                )

            except Exception as e:
                logger.exception(f"Error during bulk upload: {e}")
                return Response(
                    {"status": "error", "errors": "Internal server error during file processing."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )


class BulkUploadListAPIView(generics.ListAPIView):
    table_config_name = "bulk_upload"
    serializer_class = BulkUploadListSerializer
    permission_classes = [HasBulkUploadPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["file_name"]
    ordering_fields = ["file_name", "entity_type", "status", "created_at", "updated_at"]

    def get_permissions(self):
        upload_type = self.request.query_params.get("entity_type")
        if upload_type:
            permission_class = READ_PERMISSION_MAP.get(upload_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_queryset(self):
        queryset = BulkUpload.objects.select_related(
            "document",
            "created_by",
            "updated_by"
        ).all().order_by("-created_at")
        entity_type_value = self.request.query_params.get("entity_type")
        if entity_type_value:
            queryset = queryset.filter(entity_type=entity_type_value)
        return queryset


class BulkUploadDetailAPIView(generics.RetrieveAPIView):
    queryset = BulkUpload.objects.all()
    serializer_class = BulkUploadSerializer
    permission_classes = [HasBulkUploadPermission]


class TemplateDownloadAPIView(APIView):
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        entity_type = self.kwargs.get("entity_type")
        if entity_type:
            permission_class = READ_PERMISSION_MAP.get(entity_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def get(self, request, entity_type):
        entity_type = entity_type.lower()
        
        # New version
        model_class = BU_MODEL_MAP.get(entity_type)
        if not model_class:
            return Response(
                {"error": f"No model found for entity_type: '{entity_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            return generate_bulk_upload_template(model_class, entity_type, request=request)
        except Exception as e:
            logger.exception(f"Error generating template for {entity_type}: {e}")
            return Response(
                {"error": "Failed to generate Excel template."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# -------------------- BULK UPDATE APIs -------------------- #

class UpdateTemplateDownloadAPIView(APIView):
    """GET /api/bulk-upload/update-template/<entity_type>/"""
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        entity_type = self.kwargs.get("entity_type")
        if entity_type:
            permission_class = UPDATE_PERMISSION_MAP.get(entity_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def get(self, request, entity_type):
        entity_type = entity_type.lower()
        model_class = BU_MODEL_MAP.get(entity_type)
        if not model_class:
            return Response(
                {"error": f"No model found for entity_type: '{entity_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            return generate_bulk_update_template(model_class, entity_type, request=request)
        except Exception as e:
            logger.exception(f"Error generating update template for {entity_type}: {e}")
            return Response(
                {"error": "Failed to generate Excel update template."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class MultiValueUpdateTemplateDownloadAPIView(APIView):
    """GET /templates/<entity_type>/multi-value/download/ — Asset & Location only."""
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        entity_type = self.kwargs.get("entity_type")
        if entity_type:
            permission_class = UPDATE_PERMISSION_MAP.get(entity_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def get(self, request, entity_type):
        entity_type = entity_type.lower()
        model_class = MULTI_VALUE_BU_MODEL_MAP.get(entity_type)
        if not model_class:
            return Response(
                {"error": f"Multi-value update is not supported for entity_type: '{entity_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        mc_defs = _get_multi_choice_field_defs(model_class)
        if not mc_defs:
            return Response(
                {"error": f"No Multiple Choice custom fields are configured for '{entity_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            return generate_multi_value_update_template(model_class, entity_type, request=request, mc_defs=mc_defs)
        except Exception as e:
            logger.exception(f"Error generating multi-value update template for {entity_type}: {e}")
            return Response(
                {"error": "Failed to generate Excel multi-value update template."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AssetImageMappingTemplateDownloadAPIView(APIView):
    """GET /templates/asset_images/mapping/download/"""
    permission_classes = [HasAssetBUPermission]

    def get(self, request):
        try:
            return generate_asset_image_mapping_template()
        except Exception as e:
            logger.exception(f"Error generating asset image mapping template: {e}")
            return Response(
                {"error": "Failed to generate asset image mapping template."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class GenericBulkUpdateParseAPIView(APIView):
    """POST /api/bulk-upload/update/"""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        upload_type = self.request.data.get("upload_type")
        if upload_type:
            permission_class = UPDATE_PERMISSION_MAP.get(upload_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def post(self, request, *args, **kwargs):
        upload: Document = request.TENANT_DOCUMENTS.get("file")
        upload_type = request.data.get("upload_type")
        company_id = get_current_company_id()

        if not upload or not upload_type or not company_id:
            return Response(
                {"error": "Missing required fields (file, upload_type, company)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024 * 1024  # 50 GB
        if (upload.file_size or 0) > MAX_FILE_SIZE_BYTES:
            size_gb = round((upload.file_size or 0) / (1024 ** 3), 2)
            return Response(
                {"error": f"File too large: {size_gb} GB. Maximum allowed size is 50 GB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from apps.bulk_uploads.models import BulkUpload
            with transaction.atomic():
                bulk_upload = BulkUpload.objects.create(
                    file_name=upload.filename,
                    file_path=upload.file_path,
                    document=upload,
                    entity_type=upload_type,
                    status=BulkUpload.Status.PENDING,
                    action=BulkUpload.BUAction.EDIT,
                    created_by=request.user,
                    updated_by=request.user,
                )

            task = process_bulk_update_task.delay(
                company_id=company_id,
                upload_type=upload_type,
                document_id=str(upload.id),
                user_id=str(request.user.id),
                bulk_upload_id=str(bulk_upload.id),
            )
            return Response(
                {
                    "status": "processing",
                    "bulk_upload_id": str(bulk_upload.id),
                    "task_id": task.id,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except Exception as e:
            logger.exception(f"Error during bulk update: {e}")
            return Response(
                {"status": "error", "errors": "Internal server error during file processing."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# -------------------- MULTI-VALUE UPDATE APIs -------------------- #

class GenericBulkMultiValueUpdateParseAPIView(APIView):
    """POST /bulk-uploads/bulk-multi-value-update-parse/ — Asset & Location only."""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasBulkUploadPermission]

    def get_permissions(self):
        upload_type = self.request.data.get("upload_type")
        if upload_type:
            permission_class = UPDATE_PERMISSION_MAP.get(upload_type.lower())
            self.permission_classes = [permission_class] if permission_class else [DenyApplicationAccess]
        return super().get_permissions()

    def post(self, request, *args, **kwargs):
        upload: Document = request.TENANT_DOCUMENTS.get("file")
        upload_type = request.data.get("upload_type")
        company_id = get_current_company_id()

        if not upload or not upload_type or not company_id:
            return Response(
                {"error": "Missing required fields (file, upload_type, company)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        upload_type = upload_type.lower()
        model_class = MULTI_VALUE_BU_MODEL_MAP.get(upload_type)
        if not model_class:
            return Response(
                {"error": f"Multi-value update is not supported for entity_type: '{upload_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not _get_multi_choice_field_defs(model_class):
            return Response(
                {"error": f"No Multiple Choice custom fields are configured for '{upload_type}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024 * 1024  # 50 GB
        if (upload.file_size or 0) > MAX_FILE_SIZE_BYTES:
            size_gb = round((upload.file_size or 0) / (1024 ** 3), 2)
            return Response(
                {"error": f"File too large: {size_gb} GB. Maximum allowed size is 50 GB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                bulk_upload = BulkUpload.objects.create(
                    file_name=upload.filename,
                    file_path=upload.file_path,
                    document=upload,
                    entity_type=upload_type,
                    status=BulkUpload.Status.PENDING,
                    # Classified as EDIT — data.template_type (set by the task)
                    # distinguishes a multi-value run from a plain update.
                    action=BulkUpload.BUAction.EDIT,
                    created_by=request.user,
                    updated_by=request.user,
                )

            task = process_bulk_multi_value_update_task.delay(
                company_id=company_id,
                upload_type=upload_type,
                document_id=str(upload.id),
                user_id=str(request.user.id),
                bulk_upload_id=str(bulk_upload.id),
            )
            return Response(
                {
                    "status": "processing",
                    "bulk_upload_id": str(bulk_upload.id),
                    "task_id": task.id,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except Exception as e:
            logger.exception(f"Error during bulk multi-value update: {e}")
            return Response(
                {"status": "error", "errors": "Internal server error during file processing."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
