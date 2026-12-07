"""
URL patterns for the assets API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.company.views import (
	CompanyListCreateView,
	CompanyDetailView,
	CompanyHierarchyView,
	CompanyHistoryView,
	DepartmentListCreateView,
	DepartmentDetailView,
	DepartmentHistoryView,
	AssetIDConfigurationListCreateView,
	AssetIDConfigurationDetailView,
    CompanyProfileView,
    DepartmentDropdownListView
)

from apps.company.company_filtered_views import (
    CompanyFilteredSiteListView,
    CompanyFilteredLocationListView,
    CompanyFilteredLocationHierarchyView,
)

urlpatterns = [
    # Company endpoints
    path("companies/", CompanyListCreateView.as_view(), name="company-list"),
    path("companies/history/", CompanyHistoryView.as_view(), name="company-history"),
    path("companies/<uuid:pk>/", CompanyDetailView.as_view(), name="company-detail"),
    path("companies/<uuid:company_id>/profile/", CompanyProfileView.as_view({'get': 'retrieve', 'patch': 'partial_update'}), name="company-profile"),
    path("companies/hierarchy/", CompanyHierarchyView.as_view(), name="company-hierarchy"),
    # Department endpoints
    path("departments/", DepartmentListCreateView.as_view(), name="department-list"),
    path("departments/dropdown/", DepartmentDropdownListView.as_view(), name="department-dropdown-list"),
    path("departments/history/", DepartmentHistoryView.as_view(), name="department-history"),
    path("departments/<uuid:pk>/", DepartmentDetailView.as_view(), name="department-detail"),
	# Asset ID Configuration endpoints
    path('asset-id-configuration', AssetIDConfigurationListCreateView.as_view(), name="asset-id-configuration-list",),
    path('asset-id-configuration/<uuid:pk>/', AssetIDConfigurationDetailView.as_view(), name="asset-id-configuration-detail",),

	# Company-filtered endpoints (using company_id from token)
    path(
        "company/sites/",
        CompanyFilteredSiteListView.as_view(),
        name="company-site-list",
    ),
    path(
        "company/locations/",
        CompanyFilteredLocationListView.as_view(),
        name="company-location-list",
    ),
    path(
        "company/locations/hierarchy/",
        CompanyFilteredLocationHierarchyView.as_view(),
        name="company-location-hierarchy",
    ),
]
