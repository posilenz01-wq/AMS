"""
Custom exception handler for Asset Management System.
"""

# from rest_framework.response import Response
# from rest_framework import status
# from django.core.exceptions import ValidationError as DjangoValidationError
# from rest_framework.exceptions import ValidationError as DRFValidationError
# from django.db.utils import IntegrityError


# def custom_exception_handler(exc, context):
#     """
#     Custom exception handler for DRF.

#     Args:
#         exc: The exception object.
#         context: The context of the exception.

#     Returns:
#         Response: A DRF Response object with the error details.
#     """
#     from rest_framework.views import exception_handler
    
#     # Call REST framework's default exception handler first
#     response = exception_handler(exc, context)

#     # If the exception is not handled by DRF, handle it here
#     if response is None:
#         if isinstance(exc, DjangoValidationError):
#             return Response(
#                 {
#                     "status": "error",
#                     "code": "validation_error",
#                     "message": "Validation error",
#                     "errors": (
#                         exc.message_dict
#                         if hasattr(exc, "message_dict")
#                         else {"detail": exc.messages}
#                     ),
#                 },
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         elif isinstance(exc, IntegrityError):
#             return Response(
#                 {
#                     "status": "error",
#                     "code": "integrity_error",
#                     "message": "Database integrity error",
#                     "errors": {"detail": str(exc)},
#                 },
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         else:
#             # Generic error handling
#             return Response(
#                 {
#                     "status": "error",
#                     "code": "server_error",
#                     "message": "An unexpected error occurred",
#                     "errors": {"detail": str(exc)},
#                 },
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             )

#     # If the response is already handled by DRF, format it consistently
#     if not isinstance(response.data, dict):
#         return response

#     # Format the response data
#     formatted_data = {
#         "status": "error",
#         "code": response.data.get("code", "api_error"),
#         "message": response.data.get("detail", "An error occurred"),
#     }

#     # Add errors if available
#     if "errors" in response.data:
#         formatted_data["errors"] = response.data["errors"]
#     elif isinstance(response.data, dict) and any(
#         key != "detail" for key in response.data.keys()
#     ):
#         # If there are field-specific errors
#         errors = {}
#         for key, value in response.data.items():
#             if (
#                 key != "detail"
#                 and key != "code"
#                 and key != "status"
#                 and key != "message"
#             ):
#                 errors[key] = value
#         if errors:
#             formatted_data["errors"] = errors

#     response.data = formatted_data
#     return response

import logging
from rest_framework.views import exception_handler
from rest_framework.exceptions import ValidationError
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Django + DRF friendly exception handler.
    Ensures all errors return JSON responses cleanly.
    """

    # ✅ Convert Django ValidationError → DRF ValidationError
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            exc = ValidationError(exc.message_dict)
        else:
            exc = ValidationError(exc.messages)

    # ✅ Handle DB Integrity Errors gracefully
    if isinstance(exc, IntegrityError):
        # Need to parse the error message to extract field info, but for now just return a generic message
        error_message = str(exc)
        exc = ValidationError({"detail": f"Database constraint violated", "traceback": error_message})

    # ✅ Let DRF handle everything else
    response = exception_handler(exc, context)

    # ✅ Unhandled exception → return JSON 500
    if response is None:
        logger.error("Unhandled exception", exc_info=True)

        # Additionally need to print detailed traceback for debugging purposes

        return Response(
            {
                "detail": "Internal server error occurred.",
                "error_type": exc.__class__.__name__,
                "traceback": str(exc),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # ✅ Add debugging metadata (optional)
    if isinstance(response.data, dict):
        response.data["error_type"] = exc.__class__.__name__
        response.data["status_code"] = response.status_code
    else:
        # response.data is a list (e.g. non-field ValidationError)
        response.data = {
            "non_field_errors": response.data,
            "error_type": exc.__class__.__name__,
            "status_code": response.status_code,
        }

    return response

