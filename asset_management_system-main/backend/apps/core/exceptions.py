from rest_framework.exceptions import APIException
from rest_framework import status


class TenantNotAvailableError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Tenant not available."
    default_code = "tenant_not_available"


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Conflict."
    default_code = "conflict"