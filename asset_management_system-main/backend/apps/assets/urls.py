"""
URL patterns for the assets API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.assets.views import (
    AssetListCreateView,
    AssetDetailView,
    AssetHistoryView,
    AssetValidateView,
    AssetDropdownListView,
    DepreciationStatusesListView,
)
from apps.assets.manufacturers.views import ManufacturerListCreateView, ManufacturerDetailView, ManufacturerHistoryView, ManufacturerDropdownListView
from apps.assets.categories.views import (
    AssetCategoryView,
    AssetCategoryHistoryView,
    AssetCategoryHierarchyView,
    AssetCategoryDropdownListView
)
from apps.assets.warranties.views import AssetWarrantyListCreateView, AssetWarrantyRetrieveUpdateDestroyView
from apps.master.views import AssetStatusViewSet, AssetStatusDropdownListView

# Create a router for ViewSets
router = DefaultRouter()
router.register(r"asset-statuses", AssetStatusViewSet)

urlpatterns = [
    # Asset endpoints
    path("", AssetListCreateView.as_view(), name="asset-list"),
    path("dropdown/", AssetDropdownListView.as_view(), name="asset-dropdown-list"),
    path("validate/", AssetValidateView.as_view(), name="asset-validate"),
    # Include router URLs
    path("addon/asset-statuses/dropdown/", AssetStatusDropdownListView.as_view(), name="asset-status-dropdown-list"),
    path("addon/", include(router.urls)),
    path(
        "<uuid:pk>/",
        AssetDetailView.as_view({
            "get": "retrieve",
            "put": "update",
            "patch": "partial_update",
            "delete": "destroy"
        }),
        name="asset-detail"
    ),
    path(
        "<uuid:pk>/audit-requests/",
        AssetDetailView.as_view({'get': 'audit_requests'}),
        name="asset-audit-requests"
    ),
    path(
        "<uuid:pk>/scheduled-activities/",
        AssetDetailView.as_view({"get": "scheduled_activities"}),
        name="asset-scheduled-activities"
    ),
    path(
        "<uuid:pk>/transfer-history/",
        AssetDetailView.as_view({"get": "transfer_history"}),
        name="asset-transfer-history"
    ),
    path(
        "<uuid:pk>/documents/",
        AssetDetailView.as_view({"get": "documents", "patch": "documents"}),
        name="asset-documents"
    ),
    path("history/", AssetHistoryView.as_view(), name="asset-history"),

    path(
        "manufacturers/", ManufacturerListCreateView.as_view(), name="manufacturer-list"
    ),
    path(
        "manufacturers/dropdown/", ManufacturerDropdownListView.as_view(), name="manufacturer-dropdown-list"
    ),
    path("manufacturers/history/", ManufacturerHistoryView.as_view(), name="manufacturer-history"),
    path(
        "manufacturers/<uuid:pk>/",
        ManufacturerDetailView.as_view(),
        name="manufacturer-detail",
    ),
    
    # Asset Category endpoints
    path(
        "asset-categories/",
        AssetCategoryView.as_view({'get': 'list', 'post': 'create'}),
        name="asset-category-list",
    ),
    path(
        "asset-categories/dropdown/",
        AssetCategoryDropdownListView.as_view(),
        name="asset-category-dropdown-list",
    ),
    path(
        "asset-categories/<uuid:category_id>/",
        AssetCategoryView.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name="asset-category-detail",
    ),
    path(
        "asset-categories/history/",
        AssetCategoryHistoryView.as_view(),
        name="asset-category-history",
    ),
    path(
        "asset-categories/hierarchy/",
        AssetCategoryHierarchyView.as_view(),
        name="asset-category-hierarchy",
    ),
	path('warranties/', AssetWarrantyListCreateView.as_view(), name='assetwarranty-list-create'),
    path('warranties/<int:pk>/', AssetWarrantyRetrieveUpdateDestroyView.as_view(), name='assetwarranty-detail'),

    path('depreciation-statuses/', DepreciationStatusesListView.as_view(), name='depreciation-status-list'),
    
    # Asset Transfer endpoints
    path('transfers/', include('apps.assets.transfers.urls')),
    
    # Asset Disposal endpoints
    path('disposals/', include('apps.assets.disposals.urls')),
    
    # Asset Depreciation endpoints
    path('depreciations/', include('apps.assets.depreciations.urls')),

    # Barcode Generation endpoint SVG format
    path('<uuid:pk>/generate-barcodeimage/', AssetDetailView.as_view({'post': 'generate_barcodeimage'}), name='asset-generate-barcodeimage'),

]
