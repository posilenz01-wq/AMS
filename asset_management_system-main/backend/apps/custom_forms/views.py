import logging

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from apps.multi_tenancy import transaction
from django.db.models import F
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.contrib.contenttypes.models import ContentType

from apps.core.permissions.role_permissions import IsAuthenticated
from apps.custom_forms.permissions import (
    HasCustomFormConfigPermission,
    HasListMasterPermission,
    HasCustomFormConfigReorderPermission,
)

from apps.custom_forms.models import (
    CustomSection,
    CustomFieldDefinition,
    SystemFieldVisibility,
    ListMaster,
    ListMasterOption,
    CUSTOMFORMS_ENTITY_MAPPING,
    CFFieldType,
)
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin
from apps.custom_forms.serializers import (
    CustomSectionSerializer,
    CustomFieldDefinitionSerializer,
    SystemFieldVisibilitySerializer,
    ListMasterSerializer,
    ListMasterOptionSerializer,
    ListMasterOptionDropdownSerializer,
)
from apps.custom_forms.filters import (
    CustomSectionFilter,
    SystemFieldVisibilityFilter,
    ListMasterFilter,
    ListMasterOptionFilter,
)
from apps.custom_forms.services.validation import get_validation_rules_schema
from apps.core.pagination import StandardResultsSetPagination
from apps.core.utils.mixins import DeleteModelMixin

logger = logging.getLogger(__name__)


class CustomSectionViewSet(DeleteModelMixin, viewsets.ModelViewSet):
    """CRUD + reorder for custom sections, filtered by content_type query param."""

    permission_classes = [IsAuthenticated, HasCustomFormConfigPermission]
    serializer_class = CustomSectionSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = CustomSectionFilter
    pagination_class = StandardResultsSetPagination
    ordering_fields = ["order", "name", "created_at"]
    ordering = ["order"]

    def get_permissions(self):
        if self.action == "reorder":
            return [IsAuthenticated(), HasCustomFormConfigReorderPermission()]
        return super().get_permissions()

    def get_queryset(self):
        return CustomSection.objects.select_related("company", "content_type").prefetch_related("fields").all()
    
    def destroy(self, request, *args, **kwargs):

        # If the sections has related field definitions, prevent deletion and return a 400 with a helpful message.
        section = self.get_object()
        if section.fields.exists():
            raise ValidationError("Cannot delete. Please delete the related fields first or move them to another section.")

        deleted_order = section.order
        content_type = section.content_type

        result = super().destroy(request, *args, **kwargs)

        # Collapse the order gap for remaining active siblings after soft delete.
        CustomSection.objects.filter(
            content_type=content_type, order__gt=deleted_order
        ).update(order=F("order") - 1)

        return result

    @action(detail=True, methods=["get"], url_path="fields")
    def fields(self, request, pk=None):
        """Return all field definitions for this section."""
        
        section = self.get_object()
        
        queryset = CustomFieldDefinition.objects.select_related(
            "company", 
            "section", 
            "section__content_type", 
            "list_master"
        ).prefetch_related(
            "list_master__options"
        ).filter(section=section).order_by("order")
        serializer = CustomFieldDefinitionSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="reorder")
    def reorder(self, request):
        """
        Bulk reorder sections.
        Body: {"order": ["<uuid1>", "<uuid2>", ...]}
        Index in the list becomes the new `order` value.
        """
        ordered_ids = request.data.get("order")
        if not isinstance(ordered_ids, list):
            raise ValidationError("'order' must be a list of section UUIDs.")
        
        with transaction.atomic():
            for index, section_id in enumerate(ordered_ids):
                CustomSection.objects.filter(id=section_id).update(order=index)
        
        return Response({"detail": "Sections reordered successfully."})
        

class CustomFieldDefinitionViewSet(viewsets.ModelViewSet):
    """CRUD for custom field definitions."""

    permission_classes = [IsAuthenticated, HasCustomFormConfigPermission]
    serializer_class = CustomFieldDefinitionSerializer
    filter_backends = [OrderingFilter]
    pagination_class = StandardResultsSetPagination
    ordering_fields = ["order", "label", "created_at"]
    ordering = ["order"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action == "reorder":
            return [IsAuthenticated(), HasCustomFormConfigReorderPermission()]
        return super().get_permissions()

    def get_queryset(self):
        qs = CustomFieldDefinition.objects.select_related(
            "company", 
            "section", 
            "section__content_type", 
            "list_master"
        ).prefetch_related(
            "list_master__options"
        ).all()
        return qs
    
    @action(detail=False, methods=["post"], url_path="reorder")
    def reorder(self, request):
        """
        Bulk reorder fields.
        Body: {"order": ["<uuid1>", "<uuid2>", ...]}
        Index in the list becomes the new `order` value.
        """
        ordered_ids = request.data.get("order")
        if not isinstance(ordered_ids, list):
            raise ValidationError("'order' must be a list of field UUIDs.")
        
        with transaction.atomic():
            for index, field_id in enumerate(ordered_ids):
                CustomFieldDefinition.objects.filter(id=field_id).update(order=index)
        
        return Response({"detail": "Fields reordered successfully."})


class SystemFieldVisibilityViewSet(viewsets.ModelViewSet):
    """Read and partial-update (is_hidden / is_mandatory) for system field visibility.
    Create, delete, and full replace (PUT) are not permitted.
    """

    permission_classes = [IsAuthenticated, HasCustomFormConfigPermission]
    serializer_class = SystemFieldVisibilitySerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = SystemFieldVisibilityFilter
    pagination_class = StandardResultsSetPagination
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return SystemFieldVisibility.objects.select_related("content_type").all()

    def get_object(self):
        """Look up by slug (URL kwarg) + content_type (query param) since slug alone is not unique."""
        content_type_id = self.request.query_params.get("content_type")
        if not content_type_id:
            raise ValidationError("content_type query parameter is required.")
        slug = self.kwargs.get("pk")
        obj = get_object_or_404(
            self.get_queryset(),
            slug=slug,
            content_type_id=content_type_id,
        )
        self.check_object_permissions(self.request, obj)
        return obj

    def list(self, request, *args, **kwargs):
        """Return all system fields for the given content_type.
        Any field defined in SYSTEM_FIELD_DEFINITIONS that has no DB record yet
        is created with default visibility (visible, not mandatory) in this request.
        """
        content_type_id = request.query_params.get("content_type")
        if not content_type_id:
            raise ValidationError("content_type query parameter is required.")

        content_type_id = int(content_type_id)  # Convert to int for lookup

        content_type = get_object_or_404(ContentType, id=content_type_id)
        model_class: CustomFieldModelMixin = content_type.model_class()
        
        custom_field_enabled = getattr(model_class, "CUSTOM_FIELD_ENABLED", None)
        if not custom_field_enabled:
            raise ValidationError("No system fields defined for this content type.")
        
        system_fields = model_class.get_system_fields().values()

        records = []
        with transaction.atomic():

            # remove the unused system fields from the Table
            all_slugs = [ field["slug"] for field in system_fields ]
            SystemFieldVisibility.objects.filter(content_type_id=content_type_id).exclude(slug__in=all_slugs).delete()

            for field_def in model_class.get_system_fields().values():
                record, _ = SystemFieldVisibility.objects.get_or_create(
                    content_type=content_type,
                    slug=field_def["slug"],
                    defaults={
                        "is_hidden": field_def.get("is_hidden", False),
                        "is_mandatory": field_def.get("is_mandatory", False),
                    },
                )
                records.append(record)

        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)


class ListMasterViewSet(viewsets.ModelViewSet):
    """CRUD for List Masters (tenant-scoped option lists)."""

    permission_classes = [IsAuthenticated, HasListMasterPermission]
    serializer_class = ListMasterSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ListMasterFilter
    pagination_class = StandardResultsSetPagination
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_permissions(self):
        if self.action == "options_dropdown":
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_queryset(self):
        return ListMaster.objects.select_related("company").prefetch_related("options").all()

    @action(detail=True, methods=["get"], url_path="options")
    def options(self, request, pk=None):
        """Return all options for this list master."""
        list_master = self.get_object()
        queryset = ListMasterOption.objects.select_related("company", "list_master").filter(
            list_master=list_master
        ).order_by("order")
        serializer = ListMasterOptionSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], url_path="options/dropdown")
    def options_dropdown(self, request, pk=None):
        """RBAC-free read of options for a specific list master (dropdown use only).

        Supports optional search (`?search=`) and infinite-scroll pagination
        (`?paginate=true`, with `page`/`limit`). Omitting `paginate` preserves
        the legacy flat-array response relied on by the Radio/Checkbox field
        renderers.
        """
        list_master = get_object_or_404(ListMaster, pk=pk)
        queryset = ListMasterOption.objects.filter(
            list_master=list_master
        ).order_by("order")

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(label__icontains=search)

        if request.query_params.get("paginate", "false").lower() == "true":
            page = self.paginate_queryset(queryset)
            serializer = ListMasterOptionDropdownSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ListMasterOptionDropdownSerializer(queryset, many=True)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """Hard-delete the List Master.

        Blocked with a 400 while any custom field still uses it as its options
        source (``CustomFieldDefinition.list_master`` is ``on_delete=PROTECT``),
        so the user is told which fields to fix instead of getting a raw
        database error.
        """
        list_master = self.get_object()
        dependent_fields = list(
            list_master.field_definitions.select_related("content_type").order_by("label")
        )
        if dependent_fields:
            raise ValidationError(_list_master_in_use_message(list_master.name, dependent_fields))

        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError as exc:
            # A field was linked to this List Master after the check above.
            raise ValidationError(
                _list_master_in_use_message(
                    list_master.name,
                    [obj for obj in exc.protected_objects if isinstance(obj, CustomFieldDefinition)],
                )
            )


def _list_master_in_use_message(list_master_name, fields):
    """User-facing message naming the List Master and the custom fields that block its delete."""
    if not fields:
        return f"Cannot delete '{list_master_name}': it is still in use."

    names = []
    for field in fields:
        model_class = field.content_type.model_class() if field.content_type_id else None
        if model_class is not None:
            names.append(f"{field.label} ({str(model_class._meta.verbose_name).title()})")
        else:
            names.append(field.label)

    return (
        f"Cannot delete '{list_master_name}': it is used by field(s): "
        f"{', '.join(names)}. Remove it from these fields first."
    )


class ListMasterOptionViewSet(viewsets.ModelViewSet):
    """CRUD + reorder for ListMaster options."""

    permission_classes = [IsAuthenticated, HasListMasterPermission]
    serializer_class = ListMasterOptionSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ListMasterOptionFilter
    pagination_class = StandardResultsSetPagination
    ordering_fields = ["order", "label"]
    ordering = ["order"]

    def get_permissions(self):
        if self.action == "reorder":
            return [IsAuthenticated(), HasCustomFormConfigReorderPermission()]
        return super().get_permissions()

    def get_queryset(self):
        qs = ListMasterOption.objects.select_related(
            "company", 
            "list_master"
            ).all()
        
        return qs

    def destroy(self, request, *args, **kwargs):
        """Hard-delete the option. The pre_delete signal blocks deletion
        if the option UUID is still referenced in any target model's
        custom_field_data JSONField."""
        
        return super().destroy(request, *args, **kwargs)
            

    @action(detail=False, methods=["post"], url_path="reorder")
    def reorder(self, request, **kwargs):
        """
        Bulk reorder options.
        Body: {"order": ["<uuid1>", "<uuid2>", ...]}
        """
        ordered_ids = request.data.get("order")
        if not isinstance(ordered_ids, list):
            raise ValidationError("'order' must be a list of option UUIDs.")
                
        with transaction.atomic():
            for index, option_id in enumerate(ordered_ids):
                ListMasterOption.objects.filter(id=option_id).update(order=index)
        return Response({"detail": "Options reordered successfully."})


class FieldTypesView(APIView):
    """
    GET /custom-forms/field-types/

    Returns the list of available field types as [{label, value}] pairs.
    """
    permission_classes = [IsAuthenticated]  

    def get(self, request):
        options = [
            {"value": value, "label": label}
            for value, label in CFFieldType.choices
        ]
        return Response(options)


class FieldTypeValidationRulesView(APIView):
    """
    GET /custom-forms/field-types/<field_type>/validation-rules/

    Returns the validation-rule schema for the given field type.
    Each key in the response is an allowed rule name and its value is a
    descriptor with at least ``type`` (e.g. ``int``, ``float``, ``bool``).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, field_type: str):
        try:
            schema = get_validation_rules_schema(field_type)
        except KeyError:
            return Response(
                {"error": f"Unknown field_type: '{field_type}'."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(schema)


class CustomFormEntityOptionsView(APIView):
    """
    GET /custom-forms/entity-options/

    Returns the list of entity types available for creating a new custom form.
    Entities whose content_type already has at least one CustomSection for the
    current company are excluded — they cannot have a second form created.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Collect content_type IDs that are already "claimed" by an existing section
        # for this company (CompanyManager filters by current company automatically).
        used_ct_ids = set(
            CustomSection.objects.values_list("content_type_id", flat=True).distinct()
        )

        options = []
        for entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
            ct = ContentType.objects.get_for_model(model_class)
            if ct.id not in used_ct_ids:
                options.append({
                    "value": entity_type.value,
                    "label": str(model_class._meta.verbose_name).title(),
                    "content_type_id": str(ct.id),
                })

        return Response(options)


class CustomFormMenuView(APIView):
    """
    GET /custom-forms/menu/

    Returns the list of entities that have an active custom form for the current
    company, to be used for populating the navigation menu.

    An entity is considered "active" when at least one SystemFieldVisibility
    record exists for its content_type within the current company.
    SystemFieldVisibility records are seeded automatically when a custom form
    is first created for that entity.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # content_type IDs that have SystemFieldVisibility records for this company
        # (CompanyManager scopes the query to the current company automatically).
        active_ct_ids = set(
            SystemFieldVisibility.objects.values_list("content_type_id", flat=True).distinct()
        )

        menu_items = []
        for entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
            ct = ContentType.objects.get_for_model(model_class)
            if ct.id in active_ct_ids:
                menu_items.append({
                    "value": entity_type.value,
                    "label": str(model_class._meta.verbose_name).title(),
                    "content_type_id": str(ct.id),
                })

        return Response(menu_items)


class EntityContentTypesView(APIView):
    """
    GET /custom-forms/entity-content-types/

    Returns the content_type_id for every entity registered in
    CUSTOMFORMS_ENTITY_MAPPING.  Use this to resolve the correct
    content_type_id before calling entity-form-schema/<content_type_id>/.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        result = []
        for entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
            ct = ContentType.objects.get_for_model(model_class)
            result.append({
                "value": entity_type.value,
                "label": str(model_class._meta.verbose_name).title(),
                "content_type_id": ct.id,
            })
        return Response(result)


class EntityFormSchemaView(APIView):
    """
    GET /custom-forms/entity-form-schema/<content_type_id>/

    Resolves the model class for the given Django ContentType ID and returns
    its full form schema via `get_form_schema()` (provided by
    `CustomFieldSchemaMixin`).  Only models registered in
    `CUSTOMFORMS_ENTITY_MAPPING` are allowed.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, content_type_id):
        # Verify the content_type_id belongs to a registered entity
        allowed_ct_map = {
            ContentType.objects.get_for_model(model_class).id: model_class
            for model_class in CUSTOMFORMS_ENTITY_MAPPING.values()
        }

        if content_type_id not in allowed_ct_map:
            raise NotFound("No custom form entity found for the given content type.")

        model_class = allowed_ct_map[content_type_id]

        if not issubclass(model_class, CustomFieldSchemaMixin):
            raise ValidationError("This entity does not support custom form schemas.")

        is_mobile = request.headers.get("requesting-client") == "mobile"
        schema = model_class.get_form_schema(include_options=is_mobile)
        return Response(schema)
