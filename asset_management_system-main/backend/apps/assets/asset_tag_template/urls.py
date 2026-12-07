from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AssetTagTemplateViewSet, StickerPrintAPIView

router = DefaultRouter()

router.register(r"", AssetTagTemplateViewSet, basename="asset-tag-template")

urlpatterns = [
    path("print/", StickerPrintAPIView.as_view(), name="print-stickers"),
    path("", include(router.urls)),
]