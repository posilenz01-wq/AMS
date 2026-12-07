"""
URL patterns for the master app API.
"""

# Import path and include from django.urls
from django.urls import path
from apps.master.views import (
	AssetStatusHistoryView,
	LocationTypeListView,
    LocationTypeParentListView,
	ModelListCreateView,
    ModelHistoryAPIView,
	ModelDetailView,
	CountryListCreateView,
	CountryDetailView,
	StateListCreateView,
	StateDetailView,
	SiteListCreateView,
    SiteHistoryView,
	SiteDetailView,
	LocationListCreateView,
    LocationHistoryView,
	LocationDetailView,
	LocationAssetsView,
	LocationHierarchyView,
	ActivityTypeView,
    ActivityTypeHistoryView,
    ChecklistTemplateView,
    AssetConditionListCreateView,
    AssetConditionHistoryView,
    AssetConditionRetrieveUpdateDestroyView,
    UserGroupView,
    CostTemplateView,
    LocationAncestorsView,
    LocationDescendantsView,
    LocationByLevelView,
    ModelDropdownListView,
    SiteDropdownListView,
    LocationDropdownListView,
    AssetConditionDropdownListView,
    ChecklistTemplateDropdownListView,
    CostTemplateDropdownListView,
    UserGroupDropdownListView,
    ActivityTypeDropdownListView,
    AssetConditionDropdownListView,

)


urlpatterns = [
	
    # Model endpoints
    path("models/", ModelListCreateView.as_view(), name="model-list"),
    path("models/dropdown/", ModelDropdownListView.as_view(), name="model-dropdown-list"),
    path("models/history/", ModelHistoryAPIView.as_view(), name="model-history"),
    path("models/<uuid:pk>/", ModelDetailView.as_view(), name="model-detail"),
    # Country endpoints
    path("countries/", CountryListCreateView.as_view(), name="country-list"),
    path("countries/<uuid:pk>/", CountryDetailView.as_view(), name="country-detail"),
    # State endpoints
    path("states/", StateListCreateView.as_view(), name="state-list"),
    path("states/<uuid:pk>/", StateDetailView.as_view(), name="state-detail"),
    # Site endpoints
    path("sites/", SiteListCreateView.as_view(), name="site-list"),
    path("sites/dropdown/", SiteDropdownListView.as_view(), name="site-dropdown-list"),
    path("sites/history/", SiteHistoryView.as_view(), name="site-history"),
    path("sites/<uuid:pk>/", SiteDetailView.as_view(), name="site-detail"),
    # Location endpoints
    path("locations/", LocationListCreateView.as_view(), name="location-list"),
    path("locations/dropdown/", LocationDropdownListView.as_view(), name="location-dropdown-list"),
    path("locations/history/", LocationHistoryView.as_view(), name="location-history"),
    path("locations/<uuid:pk>/", LocationDetailView.as_view(), name="location-detail"),
    path(
        "locations/<uuid:pk>/assets/",
        LocationAssetsView.as_view(),
        name="location-assets",
    ),
    path(
        "locations/hierarchy/",
        LocationHierarchyView.as_view(),
        name="location-hierarchy",
    ),
    # MPTT-specific endpoints
    path('<uuid:pk>/ancestors/', LocationAncestorsView.as_view(), name='location-ancestors'),
    path('<uuid:pk>/descendants/', LocationDescendantsView.as_view(), name='location-descendants'),
    path('by-level/', LocationByLevelView.as_view(), name='location-by-level'),


    path("locations/types/", LocationTypeListView.as_view(), name="location-types"),
    path("locations/parent/types/", LocationTypeParentListView.as_view(), name="location-parent-types"),
    # Asset Condition endpoints
    path(
        "asset-conditions/",
        AssetConditionListCreateView.as_view(),
        name="asset-condition-list",
    ),
    path(
        "asset-conditions/dropdown/",
        AssetConditionDropdownListView.as_view(),
        name="asset-condition-dropdown-list",
    ),
    path(
        "asset-conditions/history/",
        AssetConditionHistoryView.as_view(),
        name="asset-condition-history",
    ),
    path(
        "asset-conditions/<uuid:pk>/",
        AssetConditionRetrieveUpdateDestroyView.as_view(),
        name="asset-condition-detail",
    ),
    # Asset Status endpoints
    path("asset-statuses/history/", AssetStatusHistoryView.as_view(), name="asset-status-history"),
    
]

# Schedule management endpoints
urlpatterns += [
    # Activity Type endpoints
    path(
        "schedule/activity-types/",
        ActivityTypeView.as_view({'get':'list', 'post': 'create'}),
        name="activity-type-list",
    ),
    path(
        "schedule/activity-types/dropdown/",
        ActivityTypeDropdownListView.as_view(),
        name="activity-type-dropdown-list",
    ),
    path(
        "schedule/activity-types/history/",
        ActivityTypeHistoryView.as_view(),
        name="activity-type-history",
    ),
    path(
        "schedule/activity-types/<uuid:pk>/",
        ActivityTypeView.as_view({'get':'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name="activity-type-detail",
    ),
    # Checklist Templates endpoints - Direct view references
    path(
        "schedule/checklist-templates/",
        ChecklistTemplateView.as_view({'get':'list', 'post': 'create'}),
        name="checklist-templates-list",
    ),
    path(
        "schedule/checklist-templates/dropdown/",
        ChecklistTemplateDropdownListView.as_view(),
        name="checklist-templates-dropdown-list",
    ),
    path(
        "schedule/checklist-templates/<uuid:pk>/",
        ChecklistTemplateView.as_view({'get':'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name="checklist-templates-detail",
    ),
]

# Add cost templates endpoints
urlpatterns += [
    # Cost Templates endpoints
    path(
        "schedule/cost-templates/",
        CostTemplateView.as_view({'get': 'list', 'post': 'create'}),
        name="cost-templates-list",
    ),
    path(
        "schedule/cost-templates/dropdown/",
        CostTemplateDropdownListView.as_view(),
        name="cost-templates-dropdown-list",
    ),
    path(
        "schedule/cost-templates/<uuid:pk>/",
        CostTemplateView.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name="cost-templates-detail",
    ),
]


# Add user groups endpoints
urlpatterns += [
    # User Groups endpoints
    path(
        "schedule/user-groups/",
        UserGroupView.as_view({'get': 'list', 'post': 'create'}),
        name="user-groups-list",
    ),
    path(
        "schedule/user-groups/dropdown/",
        UserGroupDropdownListView.as_view(),
        name="user-groups-dropdown-list",
    ),
    path(
        "schedule/user-groups/<uuid:pk>/",
        UserGroupView.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
        name="user-groups-detail",
    ),
]
