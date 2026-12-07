from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.audits.views import (
    AuditRequestViewSet, DetailedAuditConfigViewSet,
    SpecificAssetAuditConfigViewSet, AuditAssetViewSet,
    AuditStatusHistoryViewSet,
    AuditUserView
)

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r'audit-requests', AuditRequestViewSet, basename='audits_audit')
router.register(r'detailed-audit-configs', DetailedAuditConfigViewSet, basename='detailed_audit_config')
router.register(r'specific-audit-configs', SpecificAssetAuditConfigViewSet, basename='specific_audit_config')
router.register(r'audit-assets', AuditAssetViewSet, basename='audit_asset')
router.register(r'audit-status-history', AuditStatusHistoryViewSet, basename='audit_status_history')

# The API URLs are now determined automatically by the router
urlpatterns = [
    path('', include(router.urls)),
    path('users/', AuditUserView.as_view({'get':'list'}), name="audit-users")
]