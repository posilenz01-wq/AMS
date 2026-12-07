"""
API views for the assets app.
"""

import json
import logging
import traceback
import barcode
from barcode.writer import ImageWriter, SVGWriter
from io import BytesIO
from rest_framework import generics, status, filters, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend
from simple_history.utils import update_change_reason
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from decimal import Decimal, InvalidOperation
from django.shortcuts import get_object_or_404
from django.db import DataError, IntegrityError
from django.db.models import Case, When, Prefetch
from django.core.exceptions import ValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError
from django.forms.models import model_to_dict
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _

from apps.core.utils.helper import convert_level1_payload_to_json, parse_data_object, reparse_epc
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.core.filters import DisposedAssetFilterBackend
from apps.core.permissions.role_permissions import (
    HasAssetConditionPermission,
    IsAuthenticated,
    HasAssetPermission
)
from apps.workflows.enums import EntityType, EventType

from apps.assets.models import Asset
from apps.master.models import AssetCondition
from apps.custom_forms.utils import wrap_mobile_schema_response
from apps.assets.warranties.models import AssetWarranty
from apps.assets.financial_info.models import AssetFinancialInfo, DepreciationStatus
from apps.assets.purchase_info.models import AssetPurchaseInfo
from apps.assets.serializers import (
    AssetMobileListDropdownSerializer,
    AssetSerializer, 
    AssetListSerializer,
    AssetMobileDetailSerializer,
    AssetMobileListSerializer,
    AssetWebDropdownSerializer,
    AssetMobileDropdownSerializer,
    AssetGalleryDocumentSerializer,
    AssetGalleryDocumentMobileSerializer,
)
from apps.assets.warranties.serializers import AssetWarrantySerializer
from apps.assets.purchase_info.serializers import AssetPurchaseInfoSerializer
from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.master.serializers import (
    AssetConditionSerializer,
    AssetConditionMobileListSerializer,
    AssetConditionWebDropdownSerializer,
    AssetConditionMobileDropdownSerializer,
)
from apps.core.pagination import StandardResultsSetPagination
from apps.core.serializers.history import ModelHistorySerializer
from apps.core.storage.utils import handle_documents_from_request
from apps.core.permissions.role_access import (
    RoleLocationAccessFilterBackend,
    RoleCategoryAccessFilterBackend,
    RoleStatusVisibilityFilterBackend,
    RoleDepartmentAccessFilterBackend,
)
from apps.assets.filters import AssetFilter
from apps.table_config.services.runtime_backends import (
    CustomFieldOrderingBackend,
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)
from apps.workflows.services.workflow_template_service import WorkflowTemplateService
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
from apps.audits.models import AuditRequest, AuditAsset
from apps.audits.serializers import AuditRequestListSerializer
from apps.assets.transfers.models import AssetTransferHistory, AssetTransferRequestDetail
from apps.assets.transfers.serializers import AssetTransferHistorySerializer
from apps.schedule.models import Activity
from apps.schedule.serializers import AssetActivityListSerializer
from apps.core.storage.mixins import GalleryDocumentSerializerMixin
from apps.assets.disposals.models import AssetDisposalRequestDetail
from apps.assets.validators import validate_asset
from apps.core.utils.location import check_location_range
from apps.core.utils.mixins import DeleteModelMixin
from apps.table_config.services.runtime_backends import CustomFieldFilterBackend


logger = logging.getLogger(__name__)

class AssetListCreateView(generics.ListCreateAPIView):
    """
    List all asset or create a new one.
    """

    permission_classes = [HasAssetPermission]

    serializer_class = AssetSerializer
    queryset = Asset.objects.all().order_by("-created_at")
    # parser_classes = (MultiPartParser, FormParser, JSONParser)
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DisposedAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["asset_name", "asset_tag", "rfid_epc_id", "serial_number", "description"]
    ordering_fields = [
        # Direct Asset fields
        "asset_name",
        "asset_tag",
        "serial_number",
        "purchase_date",
        "purchase_value",
        "current_value",
        "rfid_epc_id",
        "is_disposed",
        "created_at",
        # FK related fields
        "asset_category__name",
        "asset_status__name",
        "asset_type__name",
        "asset_condition__name",
        "parent_asset__asset_name",
        "manufacturer__name",
        "model__name",
        "location__name",
        "department__name",
        "assigned_to__first_name",
        "created_by__first_name",
        "updated_by__first_name",
        # O2O related fields (AssetFinancialInfo, AssetPurchaseInfo)
        "financial_info__depreciation_rate",
        "purchase_info__invoice_date",
        "purchase_info__invoice_number",
        "purchase_info__vendor__name",
    ]
    filterset_class = AssetFilter
    # table_config_name links this view to the "asset" TableConfig in the
    # registry, enabling the cf=true runtime filter/ordering path.
    table_config_name = "asset"

    def get_filter_backends(self):
        """
        Switch filter backends based on the ?cf=true query parameter.

        cf=true  — use RuntimeDjangoFilterBackend + RuntimeOrderingBackend.
                   Filter params follow the {filter_key}__{operator} convention
                   declared in the table_config schema.
        cf=false / absent — use the static AssetFilter + OrderingFilter
                   (backward-compatible, unchanged behaviour).

        Security backends (role access, disposed filter) always run first
        regardless of the cf flag.
        """
        if self.request.query_params.get("cf") == "true":
            logger.info("Using runtime filter backends for AssetListCreateView (cf=true)")
            return [
                RoleLocationAccessFilterBackend,
                RoleCategoryAccessFilterBackend,
                RoleStatusVisibilityFilterBackend,
                RoleDepartmentAccessFilterBackend,
                DisposedAssetFilterBackend,
                RuntimeDjangoFilterBackend,
                RuntimeOrderingBackend,
                CustomFieldFilterBackend,
                CustomFieldOrderingBackend,
            ]
        
        logger.info("Using static filter backends for AssetListCreateView (cf flag not set)")
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
            
        return queryset

    def create(self, request, *args, **kwargs):
        """
        Create a new asset or trigger a workflow if a matching template exists.
        """

        try:
            # Handle the images from request object and pass to request payload
            image_ids = handle_documents_from_request(
                request, f'images', 'image_ids'
            )
            if image_ids is not None:
                request.data['image_ids'] = image_ids

            # Handle the documents from request object and pass to request payload
            document_ids = handle_documents_from_request(
                request, f'documents', 'document_ids'
            )
            if document_ids is not None:
                request.data['document_ids'] = document_ids

            # Handle the warranty documents from request object and pass to request payload
            warranties_document_ids = handle_documents_from_request(
                request, f'warranties_documents', 'document_ids', data=request.data["warranties"]
            )

            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            # Extract warranties
            warranties = request.data.get("warranties", [])
            if isinstance(warranties, str):
                try:
                    warranties = json.loads(warranties)
                except Exception:
                    warranties = []

                # Special Handling for warranties document IDs
                if warranties_document_ids is not None and warranties:
                    warranties[0]['document_ids'] = warranties_document_ids   

            # Extract purchase_info
            purchase_info = request.data.get("purchase_info", {})
            if isinstance(purchase_info, str):
                try:
                    purchase_info = json.loads(purchase_info)
                except Exception:
                    purchase_info = {}

            # Extract financial_info
            financial_info = request.data.get("financial_info", {})
            if isinstance(financial_info, str):
                try:
                    financial_info = json.loads(financial_info)
                except Exception:
                    financial_info = {}

            # Convert validated_data to a JSON-serializable format
            asset_data = parse_data_object(serializer.validated_data.copy())

            # Add asset warranties object
            asset_data['warranties'] = warranties

            # Add asset purchase_info object
            asset_data['purchase_info'] = purchase_info

            # Add asset financial_info object
            asset_data['financial_info'] = financial_info

            # Find matching workflow templates with conditions
            matching_template = WorkflowTemplateService.find_matching_templates(
                entity_type=EntityType.ASSET,
                event_type=EventType.CREATE,
                user=request.user,
                form_data=asset_data
            )

            if matching_template:
                # Trigger workflow instead of creating asset
                # Check if user is authenticated
                if not request.user.is_authenticated:
                    return Response(
                        {
                            'success': False,
                            'message': 'Authentication required to create a asset with workflow approval.'
                        },
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                # Ensure user is authenticated before triggering workflow
                result = WorkflowTriggerService.trigger_asset_workflow(
                    event_type=EventType.CREATE,
                    asset_data=asset_data,
                    user=request.user,
                    ref_obj_class=Asset

                )

                if result.get('success'):
                    return Response(result, status=status.HTTP_202_ACCEPTED)
                else:
                    return Response(result, status=status.HTTP_400_BAD_REQUEST)
            else:
                from apps.assets.workflow_handlers import AssetWorkflowHandler
                asset = AssetWorkflowHandler.create_entity(asset_data, request.user)
                response_serializer = self.get_serializer(asset)
                headers = self.get_success_headers(response_serializer.data)
                return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except DRFValidationError as e:
            # Keep the structured {field: [messages]} shape so the frontend can
            # map errors back to the field that caused them, instead of collapsing
            # it into a single stringified "detail" message.
            error_data = e.detail if isinstance(e.detail, dict) else {"non_field_errors": e.detail}
            return Response(
                {**error_data, "error_type": "ValidationError", "status_code": status.HTTP_400_BAD_REQUEST},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:

            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        ids = [x.id for x in page] if page is not None else [x.id for x in queryset]

        preserved_order = Case(*[When(id=id, then=pos) for pos, id in enumerate(ids)])

        page = Asset.objects.select_related(
            "asset_category",
            "asset_status",
            "asset_condition",
            "location",
            "department",
            "assigned_to",
            "manufacturer",
            "model",
            "parent_asset",
            "created_by",
            "updated_by",
            "financial_info",
            "purchase_info__vendor",
        ).prefetch_related(
            Prefetch(
                "warranties",
                queryset=AssetWarranty.objects.select_related("warranty_vendor", "amc_vendor"),
                to_attr="prefetched_warranties",
            )
        ).filter(id__in=ids).order_by(preserved_order)
        
        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        # Choose serializer based on client and view
        if client == 'mobile':
            if view == 'short':
                serializer = AssetMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = AssetMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = AssetWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = AssetListSerializer(data_to_serialize, many=True)

        # Return paginated or unpaginated response
        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(serializer.data)
    
class AssetConditionView(generics.ListCreateAPIView):

    permission_classes = [HasAssetConditionPermission]
    serializer_class = AssetConditionSerializer
    queryset = AssetCondition.objects.all()
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    pagination_class = StandardResultsSetPagination

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'
        view = request.headers.get('view', None)
        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = AssetConditionMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = AssetConditionMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = AssetConditionWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)
        
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
    
class AssetDetailView(DeleteModelMixin, viewsets.ModelViewSet):
    """
    Retrieve, update or delete an asset.
    """

    permission_classes = [HasAssetPermission]
    serializer_class = AssetSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DisposedAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    queryset = Asset.objects.all().select_related(
        "asset_category",
        "asset_status",
        "asset_condition",
        "location",
        "location__site",
        "last_scanned_location",
        "department",
        "assigned_to",
        "manufacturer",
        "model",
        "parent_asset",
        "financial_info",
        "purchase_info__vendor",
    ).prefetch_related(
        "warranties__warranty_vendor",
        "warranties__amc_vendor",
    )
    pagination_class = StandardResultsSetPagination
    parser_classes = (MultiPartParser, FormParser, JSONParser)


    def update(self, request, *args, **kwargs):
        """
        Update an existing asset or trigger a workflow if a matching template exists.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        request_data = convert_level1_payload_to_json(request.data.dict() if hasattr(request.data, 'dict') else request.data)

        # Handle the images from request object and pass to request payload
        image_ids = handle_documents_from_request(
            request, f'images', 'image_ids'
        )
        if image_ids is not None:
            request_data['image_ids'] = image_ids

        # Handle the documents from request object and pass to request payload
        document_ids = handle_documents_from_request(
            request, f'documents', 'document_ids'
        )
        if document_ids is not None:
            request_data['document_ids'] = document_ids

        # Handle the warranty documents from request object and pass to request payload
        for idx, warranty in enumerate(request_data.get("warranties", [])):
            warranty_document_ids = handle_documents_from_request(
                request, f'warranties_documents', 'document_ids', data=warranty
            )
            print("warranties_document_ids", warranty_document_ids)
            if warranty_document_ids is not None:
                request_data['warranties'][idx]['document_ids'] = warranty_document_ids


        # Get the serializer with the request data
        serializer = self.get_serializer(instance, data=request_data, partial=partial)
        serializer.is_valid(raise_exception=True)
        
        # Convert validated_data to a JSON-serializable format
        asset_data = parse_data_object(serializer.validated_data.copy())

        # Update asset warranties object
        asset_data['warranties'] = request_data.get("warranties", [])

        # Update asset purchase_info object
        asset_data['purchase_info'] = request_data.get('purchase_info')

        # Update asset financial_info object
        asset_data['financial_info'] = request_data.get('financial_info')

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        asset_data['change_reason'] = change_reason


        # Find matching workflow templates with conditions
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.ASSET,
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=asset_data
        )

        if matching_template:

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_asset_workflow(
                event_type='update',
                asset_data=asset_data,
                user=request.user,
                reference_object=instance,
                ref_obj_class=Asset
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            from apps.assets.workflow_handlers import AssetWorkflowHandler
            asset = AssetWorkflowHandler.update_entity(instance, asset_data, request.user)
            response_serializer = self.get_serializer(asset)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve an asset with mobile serializer if requested by mobile client.
        For mobile clients the response is wrapped as {data, schema}.
        """
        client = request.headers.get('requesting-client', None)
        if client == 'mobile':
            self.serializer_class = AssetMobileDetailSerializer
            response = super().retrieve(request, *args, **kwargs)
            return Response(wrap_mobile_schema_response(response.data, Asset), status=response.status_code)
        return super().retrieve(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a asset and its associated objects after checking for references.
        """
        instance = self.get_object()

        try:
            # Validate the asset for deletion
            validate_asset(instance)

            # Convert asset object to a JSON-serializable format
            asset_data = parse_data_object(model_to_dict(instance))

            # Update asset warranties object
            asset_data['warranties'] = []
            if instance.warranties.exists():
                asset_data['warranties'].append(parse_data_object(model_to_dict(instance.warranties.first())))

            # Update asset purchase_info / financial_info objects. Both are optional
            # reverse one-to-ones, so a plain attribute access raises when the row is missing.
            purchase_info = getattr(instance, 'purchase_info', None)
            asset_data['purchase_info'] = parse_data_object(model_to_dict(purchase_info)) if purchase_info else {}

            financial_info = getattr(instance, 'financial_info', None)
            asset_data['financial_info'] = parse_data_object(model_to_dict(financial_info)) if financial_info else {}

            # Find matching workflow templates with conditions
            matching_template = WorkflowTemplateService.find_matching_templates(
                entity_type=EntityType.ASSET,
                event_type=EventType.DELETE,
                user=request.user,
                form_data=asset_data
            )

            if matching_template:
                # Ensure user is authenticated before triggering workflow
                if not request.user.is_authenticated:
                    return Response(
                        {
                            'success': False,
                            'message': 'Authentication required to delete a asset with workflow approval.'
                        },
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                # Trigger workflow instead of deleting asset
                result = WorkflowTriggerService.trigger_asset_workflow(
                    event_type=EventType.DELETE,
                    asset_data=asset_data,
                    user=request.user,
                    reference_object=instance,
                    ref_obj_class=Asset,
                )

                if result.get('success'):
                    return Response(result, status=status.HTTP_202_ACCEPTED)
                else:
                    return Response(result, status=status.HTTP_400_BAD_REQUEST)
            else:
                from apps.assets.workflow_handlers import AssetWorkflowHandler
                AssetWorkflowHandler.destroy_entity(instance)
                return Response(status=status.HTTP_204_NO_CONTENT)
        except ValidationError as e:
            raise

        except Exception as e:
            raise ValidationError(_(f"Failed to delete asset: {str(e)}"))

    @action(detail=True, methods=['get'])
    def audit_requests(self, request, pk=None):
        """
        Get audit requests for this asset.
        """
        try:
            asset = self.get_object()

            audit_requests = AuditRequest.objects.select_related(
                "assigned_auditor", "re_verifier", "created_by"
            ).filter(audit_assets__asset=asset).distinct().order_by('-created_at')

            page = self.paginate_queryset(audit_requests)
            data_to_serialize = page if page is not None else audit_requests

            serializer = AuditRequestListSerializer(data_to_serialize, many=True)

            if page is not None:
                return self.get_paginated_response(serializer.data)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def transfer_history(self, request, pk=None):
        """
        Get transfer history for this asset.
        """
        try:
            asset = self.get_object()

            transfer_history = AssetTransferHistory.objects.select_related(
                "from_location", "to_location", "assigned_to",
                "department", "workflow_instance", "created_by"
            ).filter(asset=asset).order_by('-created_at')

            page = self.paginate_queryset(transfer_history)
            data_to_serialize = page if page is not None else transfer_history

            serializer = AssetTransferHistorySerializer(data_to_serialize, many=True)

            if page is not None:
                return self.get_paginated_response(serializer.data)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def scheduled_activities(self, request, pk=None):
        """
        Get scheduled activities for this asset.
        """
        try:
            asset = self.get_object()

            activities = Activity.objects.select_related(
                "schedule", "activity_type", "location", "user_group",
                "assigned_user", "cost_template", "checklist_template"
            ).filter(asset=asset).order_by('-created_at')

            page = self.paginate_queryset(activities)
            data_to_serialize = page if page is not None else activities

            serializer = AssetActivityListSerializer(data_to_serialize, many=True)

            if page is not None:
                return self.get_paginated_response(serializer.data)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'patch'])
    def documents(self, request, pk=None):
        """
        GET: List all documents (images and files) for this asset.
        PATCH: Add new/modify documents (add/remove) - handles both images and documents.
        """

        client = request.headers.get('requesting-client', None)

        response_serializer_class = AssetGalleryDocumentMobileSerializer if client == 'mobile' else AssetGalleryDocumentSerializer

        try:
            asset = self.get_object()

            if request.method == 'GET':
                
                serializer = response_serializer_class(asset)
                return Response(serializer.data, status=status.HTTP_200_OK)

            elif request.method == 'PATCH':
                # Handle adding/removing documents (both images and other documents)
                with transaction.atomic():
                    # Handle the images from request object and pass to request payload
                    image_ids = handle_documents_from_request(
                        request, 'images', 'image_ids'
                    )
                    
                    # Handle the documents from request object and pass to request payload
                    document_ids = handle_documents_from_request(
                        request, 'documents', 'document_ids'
                    )

                    warranty_document_ids = handle_documents_from_request(
                        request, 'warranty_documents', 'warranty_document_ids'
                    )

                    if image_ids is not None or document_ids is not None:
                        # Handle documents using the same pattern as asset update
                        # Update both images and documents
                        GalleryDocumentSerializerMixin.handle_gallery_documents_for_instance(
                            asset,   
                            image_ids=image_ids,
                            document_ids=document_ids
                        )

                    if warranty_document_ids is not None:
                        warranty = asset.warranties.first()
                        if warranty:
                            GenericDocumentSerializerMixin.handle_documents_for_instance(
                                warranty,
                                document_ids=warranty_document_ids
                            )

                    serializer = response_serializer_class(asset)
                    return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'], url_path='generate-barcodeimage')
    def generate_barcodeimage(self, request, *args, **kwargs):
        """
        Generate a barcode for the asset based on its asset_tag.
        Asset is identified via pk in the URL.
        Returns the barcode as a PNG image file.
        """
        try:
            asset = self.get_object()
            barcode_data = str(asset.asset_tag or '')

            if not barcode_data:
                return Response({'error': 'Asset has no asset_tag'}, status=status.HTTP_400_BAD_REQUEST)

            buffer = BytesIO()
            code128 = barcode.get_barcode_class('code128')
            code128(barcode_data, writer=SVGWriter()).write(buffer)

            response = HttpResponse(buffer.getvalue(), content_type='image/svg+xml')
            response['Content-Disposition'] = f'inline; filename="barcode_{barcode_data}.svg"'
            return response

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class AssetValidateView(APIView):
    """
    Generic asset validation API for audit, transfer, disposal contexts.
    """

    permission_classes = [IsAuthenticated]
    parser_classes = (JSONParser,)

    def post(self, request, *args, **kwargs):
        asset_tags = request.data.get('asset_tags', [])
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        scan_type = request.data.get('scan_type', 'barcode').lower()

        page_type = request.query_params.get('page_type')
        audit_id = request.data.get('audit_id')
        transfer_id = request.data.get('transfer_id')
        disposal_id = request.data.get('disposal_id')

        if scan_type not in ('barcode', 'rfid'):
            return Response({'error': "scan_type must be either 'barcode' or 'rfid'"}, status=status.HTTP_400_BAD_REQUEST)

        if not asset_tags:
            return Response({'error': 'asset_tags is required'}, status=status.HTTP_400_BAD_REQUEST)

        validation_results = []
        for asset_tag in asset_tags:
            if scan_type == 'rfid':
                asset_tag = reparse_epc(asset_tag)
            try:
                lookup_field = {'asset_tag': asset_tag} if scan_type == 'barcode' else {'rfid_epc_id': asset_tag}
                # Since asset_tag can have duplicates, we need additional context
                # In validation context, we should get the first match or handle multiple results
                asset = Asset.objects.filter(**lookup_field).first()
                if not asset:
                    raise Asset.DoesNotExist()
            except Asset.DoesNotExist:
                error_msg = 'Asset not found'
                validation_results.append({
                    'asset_tag': asset_tag,
                    'valid': False,
                    'error': error_msg,
                    'error_key': error_msg.lower().replace(' ', '_')
                })
                continue
            result = {'asset_tag': asset.asset_tag, 'valid': True}

            if latitude and longitude and asset.location:
                try:
                    user_lat, user_lon = float(latitude), float(longitude)
                    asset_lat, asset_lon = float(asset.location.latitude), float(asset.location.longitude)

                    if asset_lat and asset_lon:
                        if not check_location_range(user_lat, user_lon, asset_lat, asset_lon):
                            error_msg = 'Asset not within allowed location range'
                            result['valid'] = False
                            result['error'] = error_msg
                            result['error_key'] = error_msg.lower().replace(' ', '_')
                except (ValueError, AttributeError):
                    error_msg = 'Invalid location data'
                    result['valid'] = False
                    result['error'] = error_msg
                    result['error_key'] = error_msg.lower().replace(' ', '_')

            if page_type == 'audit' and audit_id and result['valid']:
                try:
                    audit_asset = AuditAsset.objects.filter(audit_request_id=audit_id, asset=asset).first()
                    result['audit_mapped'] = bool(audit_asset)
                    result['audit_status'] = audit_asset.status if audit_asset else None
                except ImportError:
                    pass

            if page_type == 'transfer' and transfer_id and result['valid']:
                try:
                    transfer_asset = AssetTransferRequestDetail.objects.filter(transfer_request_id=transfer_id, asset=asset).first()
                    result['transfer_mapped'] = bool(transfer_asset)
                    result['transfer_status'] = transfer_asset.transfer_request.status if transfer_asset else None
                except ImportError:
                    pass

            if page_type == 'disposal' and disposal_id and result['valid']:
                try:
                    disposal_asset = AssetDisposalRequestDetail.objects.filter(asset_disposal_request_id=disposal_id, asset=asset).first()
                    result['disposal_mapped'] = bool(disposal_asset)
                    result['disposal_status'] = disposal_asset.asset_disposal_request.status if disposal_asset else None
                except ImportError:
                    pass

            validation_results.append(result)

        valid_count = sum(1 for result in validation_results if result['valid'])
        invalid_count = len(validation_results) - valid_count

        return Response({
            'results': validation_results,
            'valid_count': valid_count,
            'invalid_count': invalid_count,
            'valid': invalid_count == 0
        }, status=status.HTTP_200_OK)


class AssetHistoryView(generics.RetrieveAPIView):
    """
    Get the change history for an asset.
    """

    permission_classes = [HasAssetPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the asset history.
        """

        asset_id = request.query_params.get('id')

        if asset_id:
            asset = get_object_or_404(Asset, id=asset_id)
            history_records = asset.history.all()
        else:
            history_records = Asset.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=AssetSerializer)
        return Response(serializer.data)

# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class AssetDropdownListView(generics.ListAPIView):
    """
    List all asset.
    """

    permission_classes = [IsAuthenticated]

    serializer_class = AssetSerializer
    queryset = Asset.objects.all().order_by("-created_at")
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DisposedAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["asset_name", "asset_tag", "serial_number", "description"]
    ordering_fields = [
        "asset_name",
        "asset_tag",
        "asset_category__name",
        "asset_status__name",
        "asset_condition__name",
        "parent_asset__asset_name",
        "manufacturer__name",
        "model__name",
        "location__name",
        "department__name",
        "purchase_date",
        "purchase_value",
        "current_value",
        "assigned_to__first_name",
        "created_at",
    ]
    filterset_class = AssetFilter

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)
        
        if client == 'mobile':
            if view == 'short':
                return AssetMobileDropdownSerializer
            else:
                return AssetMobileListDropdownSerializer
        else:    
            return AssetWebDropdownSerializer

class DepreciationStatusesListView(APIView):
    def get(self, request):
        """
        Get a list of all available depreciation statuses.

        Returns:
            Response: A response containing a list of available depreciation statuses.
        """
        statuses = [{"value": status.value, "label": status.label} for status in DepreciationStatus]
        return Response(statuses)