from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.documents.views import (
    DocumentViewSet,
    DocumentUploadView,
    document_config_view,
)

router = DefaultRouter()
router.register(r'documents', DocumentViewSet, basename='document')

urlpatterns = [
	path("", include(router.urls)),
    
    path("uploads/", DocumentUploadView.as_view(), name="document-upload"),

    # Configuration endpoint for size limits, allowed types, etc. could be added here
    path("config/", document_config_view, name="document-config"),

]