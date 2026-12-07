# middlewares.py
import logging

logger = logging.getLogger(__name__)

class ApplicationFlagMiddleware:
    """
    Middleware for maintaining tenant/admin context throughout the request lifecycle.
    Detects if the request is for admin-portal endpoints and sets a flag.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # ---- before view ----
        if request.path.startswith("/admin-portal"):
            # Set custom flag/variable
            request.is_admin_portal = True
            logger.info("ApplicationRouterMiddleware: Detected admin-portal request.")
        else:
            request.is_admin_portal = False
            logger.info("ApplicationRouterMiddleware: Detected non-admin-portal request.")

        try:
            # Pass the request down the chain
            response = self.get_response(request)
        finally:
            # ---- after response ----
            # Clear the flag to avoid leakage across requests
            if hasattr(request, "is_admin_portal"):
                delattr(request, "is_admin_portal")
                logger.info("ApplicationRouterMiddleware: Cleared admin-portal flag.")

        return response
