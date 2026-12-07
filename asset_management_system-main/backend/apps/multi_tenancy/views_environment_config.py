import logging

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.infrastructure.utils import get_infra_provider, is_onprem
from apps.core.permissions.role_permissions import IsSuperAdminUser
from apps.multi_tenancy.services.environment_check_service import EnvironmentCheckService
from apps.multi_tenancy.services.infra_status_service import InfraStatusService

logger = logging.getLogger(__name__)


class InfraInfoView(APIView):
    """GET the deployment mode so the admin portal can adapt (provider/region/SSO).

    Returns only the non-sensitive deployment mode — the single source of truth
    for whether the portal is running on-prem or in the cloud.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "infra_provider": get_infra_provider(),
            "is_onprem": is_onprem(),
        })


class EnvironmentCheckView(APIView):
    """GET the predefined environment-variable check for the current infra.

    Returns booleans only (never secret values).
    """

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(EnvironmentCheckService.check())


class InfraStatusView(APIView):
    """GET live infrastructure status (Key Vault availability / seal state).

    Performs live network probes, so it is kept separate from the settings-only
    environment check. Sealed state applies to on-prem (HashiCorp) only; cloud
    deployments report it as not applicable.
    """

    permission_classes = [IsSuperAdminUser]

    def get(self, request):
        return Response(InfraStatusService.check())
