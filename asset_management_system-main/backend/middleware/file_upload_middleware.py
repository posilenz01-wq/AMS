import json
import uuid
import logging
import re
from typing import Dict, List, Set
from django.conf import settings
from django.http import JsonResponse, HttpRequest
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth.models import AnonymousUser
from apps.documents.models import Document

logger = logging.getLogger(__name__)

class FileUploadMiddleware(MiddlewareMixin):
    """
    Middleware to handle file uploads on trusted endpoints
    Processes files before they reach the view
    """
    
    def __init__(self, get_response):
        """Initialize the middleware."""
        super().__init__(get_response)
        logger.info("FileUploadMiddleware: Middleware initialized successfully")
        logger.info(f"FileUploadMiddleware: Trusted endpoints configured: {len(self.DOCUMENT_TRUSTED_ENDPOINTS)}")
        for i, endpoint in enumerate(self.DOCUMENT_TRUSTED_ENDPOINTS):
            logger.info(f"FileUploadMiddleware: Endpoint {i+1}: {endpoint['pattern']} ({endpoint['methods']})")
    
    # ✅ TRUSTED ENDPOINTS - Only these can receive file uploads
    DOCUMENT_TRUSTED_ENDPOINTS = [
        # Floorplan upload
        {
            'pattern': r'^/api/v1/floor-plans/upload/?$',
            'methods': ['POST'],
        },
        # Floorplan image update
        {
            'pattern': r'^/api/v1/floor-plans/list/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/update-image/?$',
            'methods': ['PATCH'],
        },
        # Assets
        {
            'pattern': r'^/api/v1/assets/?$',
            'methods': ['POST'],
        },
        {
            'pattern': r'^/api/v1/assets/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/?$',
            'methods': ['PUT', 'PATCH'],
        },
        {
            'pattern': r'^/api/v1/assets/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/documents/?$',
            'methods': ['PATCH'],
        },
        # Documents upload (both singular and plural)
        {
            'pattern': r'^/api/v1/documents/uploads?/?$',
            'methods': ['POST'],
        },
        # Asset-specific document uploads
        {
            'pattern': r'^/api/v1/assets/.+/documents/?$',
            'methods': ['POST'],
        },
        # Transfer Requests
        {
            'pattern': r'^/api/v1/assets/transfers/requests/?$',
            'methods': ['POST'],
        },
        #  Disposal Requests
        {
            'pattern': r'^/api/v1/assets/disposals/requests/?$',
            'methods': ['POST'],
        },
        # Bulk Upload — Create
        {
            'pattern': r'^/api/v1/bulk-uploads/bulk-upload-parse/?$',
            'methods': ['POST'],
        },
        # Bulk Upload — Update
        {
            'pattern': r'^/api/v1/bulk-uploads/bulk-update-parse/?$',
            'methods': ['POST'],
        },
        # Bulk Upload — Multi-Value Update
        {
            'pattern': r'^/api/v1/bulk-uploads/bulk-multi-value-update-parse/?$',
            'methods': ['POST'],
        },
        # bulk-uploads/generic-entity-file-upload/
        # Accepts both archive (zip_file) and spreadsheet (mapping_file) — validation at task level
        {
            'pattern': r'^/api/v1/bulk-uploads/generic-entity-file-upload/?$',
            'methods': ['POST'],
        },
        # Schedule Attachments
        # POST /api/v1/schedule/schedules/
        {
            'pattern': r'^/api/v1/schedule/schedules/?$',
            'methods': ['POST'],
        },
        # Schedule Attachments
        # POST /api/v1/schedule/schedules/<uuid>/
        {
            'pattern': r'^/api/v1/schedule/schedules/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/?$',
            'methods': ['PUT', 'PATCH'],
        },
        # /api/v1/schedule/activities/1ddf7bc5-65fb-4393-ae41-39bf2f7838fe/complete/
        {
            'pattern': r'^/api/v1/schedule/activities/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/complete/?$',
            'methods': ['POST'],
        },
        # Asset Tag Template — image elements
        {
            'pattern': r'^/api/v1/asset-tag-template/?$',
            'methods': ['POST'],
        },
        {
            'pattern': r'^/api/v1/asset-tag-template/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/?$',
            'methods': ['PUT', 'PATCH'],
        },
    ]
    
    def process_request(self, request: HttpRequest):
        """
        Process incoming request for file uploads on trusted endpoints
        """
        
        from apps.core.storage.manager import get_storage_manager
        from apps.core.company_context import get_current_company_id
        from apps.documents.service import DocumentService
        
        # Always log that we're processing the request  
        logger.info(f"🔵 FileUploadMiddleware: ENTRY - Processing request {request.method} {request.path_info}")
        logger.debug(f"FileUploadMiddleware: Request has FILES: {bool(request.FILES)}")
        
        # only process document if it is not the admin portal
        if getattr(request, 'is_admin_portal', False):
            logger.debug("FileUploadMiddleware: Skipping admin portal request for file upload processing")
            return None
        else:
            logger.info("FileUploadMiddleware: Processing non-admin portal request")

            # Ensure TENANT_DOCUMENTS is always set
            if not hasattr(request, 'TENANT_DOCUMENTS'):
                setattr(request, 'TENANT_DOCUMENTS', {})

            tenant_id = get_current_company_id()

            if not tenant_id:
                logger.warning("FileUploadMiddleware: No tenant ID found, skipping file upload processing")
                return None

            # Handling only tenant related requests
            # check if there is any "tenant_document_ids" in the request payload 
            # if we found so, then we skip processing here and we convert the uuids into Document objects
            payload = {}
            
            if request.content_type == 'application/json':
                try:
                    payload = json.loads(request.body)
                except json.JSONDecodeError:
                    payload = {}
            
            # This is to handle the case where the request is to link existing documents
            # instead of uploading new ones
            TENANT_DOCUMENTS = {}
            if 'tenant_document_ids' in payload:

                document_ids = payload.get('tenant_document_ids', {})
                for key, value in document_ids.items():
                    if isinstance(value, list):
                        # Fix N+1 query: use select_related for uploaded_by
                        documents = Document.objects.select_related('uploaded_by').filter(id__in=value)
                        TENANT_DOCUMENTS[key] = list(documents)
                    else:
                        try:
                            # Fix N+1 query: use select_related for uploaded_by
                            document = Document.objects.select_related('uploaded_by').get(id=value)
                            TENANT_DOCUMENTS[key] = document
                        except Document.DoesNotExist:
                            continue
                
                setattr(request, 'TENANT_DOCUMENTS', TENANT_DOCUMENTS)
                return None
            
            # if the request is not from the trusted endpoints, skip processing
            # soft handling: just skip processing
            if not self._is_trusted_endpoint(request):
                logger.info("FileUploadMiddleware: Request not from trusted endpoint, skipping file upload processing")
                return None
            
            # Handle multipart data for PUT/PATCH requests
            if request.method in ['PUT', 'PATCH'] and request.content_type and request.content_type.startswith('multipart/form-data'):
                logger.info("FileUploadMiddleware: Handling PUT/PATCH multipart data")
                self._parse_multipart_request(request)

            # If we have tenant documents, we need to process them

            files = request.FILES
            uploaded_by = request.user if request.user and not isinstance(request.user, AnonymousUser) else None

            manager = get_storage_manager(tenant_id)

            errors = {}

            logger.info(f"FileUploadMiddleware: Processing {len(request.FILES)} uploaded files")

            allowed_file_categories = self._get_allowed_file_categories(request)
            logger.info(f"FileUploadMiddleware: Allowed file categories for this endpoint: {allowed_file_categories}")

            for key, value in request.FILES.lists():
                files = request.FILES.getlist(key)
                if files and len(files) == 1:
                    try:
                        document = DocumentService.upload_document(manager, files[0], uploaded_by=uploaded_by, raise_exception=True, allowed_fc=allowed_file_categories)
                        TENANT_DOCUMENTS[key] = document
                    except Exception as e:
                        logger.error(f"FileUploadMiddleware: Error uploading document for key {key}: {str(e)}", exc_info=True)
                        errors[key] = str(e)
                
                elif files and len(files) > 1:
                    document_list = []
                    for file_obj in files:
                        try:
                            document = DocumentService.upload_document(manager, file_obj, uploaded_by=uploaded_by, raise_exception=True, allowed_fc=allowed_file_categories)
                            document_list.append(document)
                        except Exception as e:
                            logger.error(f"FileUploadMiddleware: Error uploading document for key {key}: {str(e)}", exc_info=True)
                            if key not in errors:
                                errors[key] = []
                            errors[key].append(str(e))
                    
                    TENANT_DOCUMENTS[key] = document_list
            
            setattr(request, 'TENANT_DOCUMENTS', TENANT_DOCUMENTS)
        
        return None  # Continue to view
    
    def process_response(self, request: HttpRequest, response: JsonResponse):

        """Log response details"""

        # only process document if it is not the admin portal
        if getattr(request, 'is_admin_portal', False):
            logger.info("FileUploadMiddleware: Skipping admin portal request for file upload processing")
        else:
            logger.info("FileUploadMiddleware: Processing non-admin portal request")

            from apps.documents.models import Document

            TENANT_DOCUMENTS = getattr(request, 'TENANT_DOCUMENTS', {})

            uploaded_by = request.user if request.user and not isinstance(request.user, AnonymousUser) else None

            document_ids = []
            for key, value in TENANT_DOCUMENTS.items():
                    if isinstance(value, list):
                        for doc in value:
                            document_ids.append(str(doc.id))
                    else:
                        document_ids.append(str(value.id))

            if document_ids:
                # Upload set the uploaded_by field for each document
                Document.objects.filter(id__in=document_ids, uploaded_by__isnull=True).update(
                    uploaded_by= uploaded_by
                )

            logger.info(f"🔵 FileUploadMiddleware: EXIT - Processed request {request.method} {request.path_info} with status {response.status_code}")
        
        return response
    
    def _is_trusted_endpoint(self, request: HttpRequest) -> bool:
        """Check if the request path matches any trusted endpoint"""
        
        path = request.path_info
        method = request.method
        logger.info(f"FileUploadMiddleware: Checking trusted endpoint for {method} {path}")
        
        for i, endpoint in enumerate(self.DOCUMENT_TRUSTED_ENDPOINTS):
            pattern = endpoint['pattern']
            methods = endpoint['methods']
            
            logger.debug(f"FileUploadMiddleware: Testing pattern {i+1}: '{pattern}' for methods {methods}")
            
            try:
                if re.match(pattern, path) and method in methods:
                    logger.info(f"FileUploadMiddleware: ✅ Matched pattern '{pattern}' for {method} {path}")
                    return True
                else:
                    logger.debug(f"FileUploadMiddleware: ❌ No match for pattern '{pattern}'")
            except re.error as e:
                logger.error(f"FileUploadMiddleware: Invalid regex pattern '{pattern}': {str(e)}")
        
        logger.warning(f"FileUploadMiddleware: No trusted endpoint found for {method} {path}")
        return False
    
    def _get_allowed_file_categories(self, request: HttpRequest) -> List[str]:
        """Get allowed file categories for the matched trusted endpoint"""
        
        path = request.path_info
        method = request.method

        default_categories = list(settings.FILE_CATEGORIES.keys())
        default_categories.append('other')
        
        for endpoint in self.DOCUMENT_TRUSTED_ENDPOINTS:
            pattern = endpoint['pattern']
            methods = endpoint['methods']
            
            if re.match(pattern, path) and method in methods:
                return endpoint.get('allowed_file_categories', default_categories)
        
        return []
    
    def _parse_multipart_request(self, request):
        """
        Parse multipart data for PUT/PATCH requests
        """
        try:
            from django.http.multipartparser import MultiPartParser
            from django.http import QueryDict
            from django.core.files.uploadhandler import MemoryFileUploadHandler, TemporaryFileUploadHandler
            from io import BytesIO
            
            logger.info("FileUploadMiddleware: Parsing multipart data for PUT/PATCH request")
            
            # Get the content type and boundary
            content_type = request.META.get('CONTENT_TYPE', '')
            if 'boundary=' in content_type:
                # Set up upload handlers
                upload_handlers = [
                    MemoryFileUploadHandler(),
                    TemporaryFileUploadHandler()
                ]
                
                # Parse the multipart data
                parser = MultiPartParser(request.META, BytesIO(request.body), upload_handlers)
                post_data, files = parser.parse()
                
                # Set the parsed data
                request._post = post_data
                request._files = files
                
                logger.info(f"FileUploadMiddleware: Successfully parsed multipart data - POST keys: {list(post_data.keys())}, FILES keys: {list(files.keys())}")
            else:
                logger.warning("FileUploadMiddleware: No boundary found in content type for multipart parsing")
                
        except Exception as e:
            logger.error(f"FileUploadMiddleware: Error parsing multipart data: {str(e)}", exc_info=True)
