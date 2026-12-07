from django.urls import path

from apps.table_config.views import (
    EmptyOptionsView,
    TablePreferenceFieldOperationView,
    TablePreferenceOperationView,
    TablePreferenceView,
    TableSchemaView,
    TableViewCloneView,
    TableViewDeleteView,
    TableViewListView,
)

urlpatterns = [
    # Empty-options stub for unmapped FK dropdowns — must come before <table_name> patterns.
    path(
        "empty-options/",
        EmptyOptionsView.as_view(),
        name="table-config-empty-options",
    ),
    # Full merged schema (static config + user overrides + custom fields)
    # Accepts optional ?view=<view_name> query param (defaults to "default").
    path(
        "<str:table_name>/schema/",
        TableSchemaView.as_view(),
        name="table-config-schema",
    ),
    # Named-view management — must come before the preferences patterns.
    # "clone/" is a literal segment and must precede <str:view_name>/.
    path(
        "<str:table_name>/views/clone/",
        TableViewCloneView.as_view(),
        name="table-config-view-clone",
    ),
    path(
        "<str:table_name>/views/<str:view_name>/",
        TableViewDeleteView.as_view(),
        name="table-config-view-delete",
    ),
    path(
        "<str:table_name>/views/",
        TableViewListView.as_view(),
        name="table-config-view-list",
    ),
    # Single-field operation — most specific, must come before the bulk and legacy patterns.
    # PATCH body: {"value": <typed>}
    # Accepts optional ?view=<view_name> query param.
    path(
        "<str:table_name>/preferences/<str:operation>/<str:field>/",
        TablePreferenceFieldOperationView.as_view(),
        name="table-config-preference-field-operation",
    ),
    # Bulk / merged-read operation
    # GET  → merged flat projection {col_key: effective_value}
    # PATCH body: {col_key: value, ...}
    # Accepts optional ?view=<view_name> query param.
    path(
        "<str:table_name>/preferences/<str:operation>/",
        TablePreferenceOperationView.as_view(),
        name="table-config-preference-operation",
    ),
    # Legacy full-delta CRUD — kept for backward compatibility.
    # Accepts optional ?view=<view_name> query param.
    path(
        "<str:table_name>/preferences/",
        TablePreferenceView.as_view(),
        name="table-config-preferences",
    ),
]
