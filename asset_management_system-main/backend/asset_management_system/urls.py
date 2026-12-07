"""
URL Configuration for Asset Management System.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.core.docs import get_swagger_urls
from apps.core.views import CeleryTaskStatusAPIView
from django.http import JsonResponse

# Import location views from floor_plans views package (now consolidated)
# from apps.floor_plans.views import LocationFloorPlansView, LocationHierarchyView

API_V1_PREFIX = "api/v1"

# ✅ Custom JSON 404 handler
def custom_404(request, exception=None):
    return JsonResponse(
        {
            "detail": "Endpoint not found.",
            "error_type": "NotFound",
            "status_code": 404,
        },
        status=404
    )


# ✅ Django will automatically pick this up
handler404 = custom_404

urlpatterns = [
    # Prometheus metrics endpoint — scraped by Prometheus pod-discovery
    path("", include("django_prometheus.urls")),
    # Admin
    path("admin/", admin.site.urls),
    # API Documentation (Swagger/OpenAPI)
    *get_swagger_urls(),
    # API v1 endpoints
    path(f"{API_V1_PREFIX}/", include("apps.core.core_urls")),
    path(
        f"{API_V1_PREFIX}/assets/",
        include("apps.assets.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/asset-tag-template/",
        include("apps.assets.asset_tag_template.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/company/",
        include("apps.company.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/suppliers/",
        include("apps.suppliers.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/documents/",
        include("apps.documents.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/users/",
        include("apps.users.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/reporting/",
        include("apps.reporting.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/dashboard/",
        include("apps.dashboard.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/notifications/",
        include("apps.notifications.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/transactions/",
        include("apps.transactions.urls"),
    ),
    path(f"{API_V1_PREFIX}/rfid/", include("apps.rfid.urls")),
    path(
        f"{API_V1_PREFIX}/master/",
        include("apps.master.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/schedule/",
        include("apps.schedule.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/workflows/",
        include("apps.workflows.api.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/audits/",
        include("apps.audits.urls"),
    ),
    path(
        f"{API_V1_PREFIX}/workflows/approvals/",
        include("apps.workflows.api.urls_approval"),
    ),
    # Direct endpoints to match frontend expectations
    # Approval levels are now included in the workflows app URLs
    path(
        f"{API_V1_PREFIX}/roles/",
        include("apps.workflows.api.urls_roles"),
    ),
    path(
        f"{API_V1_PREFIX}/approval-modes/",
        include("apps.workflows.api.urls_approval_modes"),
    ),
    # Health check endpoint
    path("health/", include("apps.core.urls")),
    path("api/v1/", include("apps.bulk_uploads.urls")),
    
    # Floor plans endpoints
    path(
        f"{API_V1_PREFIX}/floor-plans/",
        include("apps.floor_plans.urls"),
    ),

    # Custom Forms endpoints
    path(
        f"{API_V1_PREFIX}/custom-forms/",
        include("apps.custom_forms.urls"),
    ),

    # Table Configuration endpoints
    path(
        f"{API_V1_PREFIX}/table-config/",
        include("apps.table_config.urls"),
    ),
    
    # # Location-based floor plan endpoints (consolidated under floor-plans namespace)
    # path(
    #     f"{API_V1_PREFIX}/floor-plans/locations/<uuid:location_id>/floor-plans/",
    #     LocationFloorPlansView.as_view(),
    #     name="floor-plans-location-floor-plans"
    # ),
    # path(
    #     f"{API_V1_PREFIX}/floor-plans/locations/hierarchy/",
    #     LocationHierarchyView.as_view(),
    #     name="floor-plans-location-hierarchy"
    # ),

    # Multi-tenancy management endpoints [Admin Portal]
    path(
        f"admin-portal/{API_V1_PREFIX}/",
        include("apps.multi_tenancy.urls"),
    ),
    
    path('runner/tasks/<str:task_id>/', CeleryTaskStatusAPIView.as_view(), name='task-status'),
]

# Serve static and media files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

    # Debug toolbar
    import debug_toolbar

    urlpatterns.append(path("__debug__/", include(debug_toolbar.urls)))
