import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions.role_permissions import IsSuperAdminUser
from apps.multi_tenancy.services.storage_config_service import StorageConfigService

logger = logging.getLogger(__name__)


class StorageCorsConfigView(APIView):
    """GET the persisted global CORS allowed-origins list / PUT to replace it."""

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response({"allowed_origins": StorageConfigService.get_cors_origins()})

    def put(self, request):
        origins = request.data.get("allowed_origins")
        if origins is None:
            return Response(
                {"error": "'allowed_origins' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            cleaned = StorageConfigService.set_cors_origins(origins, admin_user=request.user)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"allowed_origins": cleaned})


class StorageCorsApplyView(APIView):
    """POST to asynchronously push the persisted global CORS allowed-origins list out to every active organization's storage backend."""

    permission_classes = [IsSuperAdminUser]

    def post(self, request):
        from apps.multi_tenancy.tasks import apply_storage_cors_to_all_tenants

        origins = StorageConfigService.get_cors_origins()
        if not origins:
            return Response(
                {"error": "No allowed origins configured. Save a list before applying."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        task = apply_storage_cors_to_all_tenants.delay(origins, str(request.user.id))

        return Response({
            "message": "CORS configuration apply started (in Background).",
            "status": "in-progress",
            "task_id": str(task.id),
        })
