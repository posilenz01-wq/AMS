"""
URL patterns for the master app API.
"""

from django.urls import path
from apps.suppliers.views import (
    SupplierListCreateView,
    SupplierDetailView,
    SupplierHistoryView,
    SupplierDropdownListView
)


urlpatterns = [
	# Supplier endpoints
    path(
        "suppliers/",
        SupplierListCreateView.as_view(),
        name="master-supplier-list",
    ),
    path(
        "suppliers/dropdown/",
        SupplierDropdownListView.as_view(),
        name="master-supplier-dropdown-list",
    ),
    path(
        "suppliers/history/",
        SupplierHistoryView.as_view(),
        name="master-supplier-history",
    ),
    path(
        "suppliers/<uuid:supplierId>/",
        SupplierDetailView.as_view(),
        name="master-supplier-detail",
    ),
    
]