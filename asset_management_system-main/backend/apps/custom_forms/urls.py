from django.urls import path, include, re_path
from rest_framework.routers import DefaultRouter
from apps.custom_forms.views import (
    CustomSectionViewSet,
    CustomFieldDefinitionViewSet,
    SystemFieldVisibilityViewSet,
    ListMasterViewSet,
    ListMasterOptionViewSet,
    CustomFormEntityOptionsView,
    CustomFormMenuView,
    FieldTypesView,
    FieldTypeValidationRulesView,
    EntityFormSchemaView,
    EntityContentTypesView,
)

router = DefaultRouter()
router.register(r"sections", CustomSectionViewSet, basename="custom_forms_section")
router.register(r"custom-fields", CustomFieldDefinitionViewSet, basename="custom_forms_field")
router.register(r"list-masters", ListMasterViewSet, basename="custom_forms_list_master")
router.register(r"list-master-options", ListMasterOptionViewSet, basename="custom_forms_option")

urlpatterns = [
    path("", include(router.urls)),

    # system-fields list + detail — registered manually so the pk segment
    # allows dots (e.g. "warranties[*].insurance_end_date").
    # DefaultRouter generates [^/.]+  which strips everything after the first dot.
    path(
        "system-fields/",
        SystemFieldVisibilityViewSet.as_view({"get": "list"}),
        name="custom_forms_system_field-list",
    ),
    re_path(
        r"^system-fields/(?P<pk>[^/]+)/$",
        SystemFieldVisibilityViewSet.as_view({"get": "retrieve", "patch": "partial_update", "put": "update"}),
        name="custom_forms_system_field-detail",
    ),

    # Field type choices
    path(
        "field-types/",
        FieldTypesView.as_view(),
        name="custom_forms_field-types",
    ),

    # Validation rules schema for a specific field type
    path(
        "field-types/<str:field_type>/validation-rules/",
        FieldTypeValidationRulesView.as_view(),
        name="custom_forms_field-type-validation-rules",
    ),

    # Entity dropdown options for the "Create Custom Form" screen
    path(
        "entity-options/",
        CustomFormEntityOptionsView.as_view(),
        name="custom_forms_entity-options",
    ),

    # Navigation menu: entities that already have an active custom form
    path(
        "menu/",
        CustomFormMenuView.as_view(),
        name="custom_forms_menu",
    ),

    # Entity → content_type_id lookup (all registered entities)
    path(
        "entity-content-types/",
        EntityContentTypesView.as_view(),
        name="custom_forms_entity-content-types",
    ),

    # Full form schema for a specific entity identified by its ContentType ID
    path(
        "entity-form-schema/<int:content_type_id>/",
        EntityFormSchemaView.as_view(),
        name="custom_forms_entity-form-schema",
    ),

]
