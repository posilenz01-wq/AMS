"""
API views for the master app.
"""

import math


from rest_framework import generics, filters
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.http import HttpResponseRedirect

from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from apps.core.permissions.role_permissions import (
    IsAuthenticated
)
from apps.core.pagination import StandardResultsSetPagination
from apps.documents.models import (
    Document
)
from apps.documents.serializers import (
    DocumentSerializer
)


class DocumentViewSet(ModelViewSet):
    """
    ViewSet for managing documents.
    """
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def create(self, request, *args, **kwargs):
        
        raise NotImplementedError("Use the /uploads/ endpoint to upload documents.")
    
    def update(self, request, *args, **kwargs):
        
        raise NotImplementedError("Document updates are not supported via this endpoint.")
    
    def partial_update(self, request, *args, **kwargs):

        raise NotImplementedError("Document updates are not supported via this endpoint.")

    @action(detail=True, methods=["get"], permission_classes=[AllowAny])
    def download(self, request, pk=None):
        """
        GET: Redirect to signed download URL
        
        Usage:
            GET /api/documents/{id}/download/
            GET /api/documents/{id}/download/?redirect=false  -> {"download_url": "..."}

        Flow:
            1. Check permissions
            2. Generate signed Azure URL (expires in 1 hour)
            3. Redirect browser to Azure
            4. Azure serves file directly (fast!)

        The frontend downloads over XHR, and an XHR that follows a cross-origin
        redirect sends `Origin: null`, which storage CORS rejects. With
        redirect=false the signed URL is returned as JSON so the frontend can
        fetch it directly (same flow as notification downloads).
        """
        document = self.get_object()
        
        # Generate signed URL (expires in 1 hour)
        try:
            download_url = document.get_download_url(expire_seconds=1209600)
            
            # # Log access
            # self._log_document_access(document, request.user, 'download')
            
            # # Update stats
            # document.download_count = models.F('download_count') + 1
            # document.last_accessed_at = timezone.now()
            # document.save(update_fields=['download_count', 'last_accessed_at'])
            
            if request.query_params.get('redirect', 'true') == 'false':
                return Response({'download_url': download_url})

            # Redirect to Azure Blob Storage
            return HttpResponseRedirect(download_url)
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate download URL: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=["get"], permission_classes=[AllowAny])
    def inline(self, request, pk=None):
        """
        GET: Redirect to signed inline URL
        
        Usage:
            GET /api/documents/{id}/inline/
            
        Use for:
            - PDF preview in browser
            - Image display
            - Video streaming
        """
        document = self.get_object()
        
        # # Check if document supports inline viewing
        # if not document.mime_type.startswith(('image/', 'video/', 'application/pdf')):
        #     return Response(
        #         {'error': 'This document type does not support inline viewing'},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )
        
        try:
            inline_url = document.get_inline_url(expire_seconds=3600)
            
            # # Log access
            # self._log_document_access(document, request.user, 'view')
            
            # # Update stats
            # document.view_count = models.F('view_count') + 1
            # document.last_accessed_at = timezone.now()
            # document.save(update_fields=['view_count', 'last_accessed_at'])
            
            # Redirect to Azure Blob Storage
            # return HttpResponseRedirect(inline_url)

            # Stream from Azure through Django
            import requests
            import mimetypes
            from django.http import StreamingHttpResponse
            azure_response = requests.get(inline_url, stream=True)
            azure_response.raise_for_status()

            content_type = document.mime_type
            if not content_type or content_type == 'application/octet-stream':
                content_type, _ = mimetypes.guess_type(document.filename)
                if not content_type:
                    content_type = 'application/octet-stream'
            
            # Create streaming response
            response = StreamingHttpResponse(
                azure_response.iter_content(chunk_size=8192),
                content_type=content_type
            )
            
            # Set headers
            response['Content-Disposition'] = f'inline; filename="{document.filename}"'
            response['Content-Length'] = azure_response.headers.get('Content-Length', document.file_size)
            
            return response
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate inline URL: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DocumentUploadView(APIView):
    """
    POST: Upload a document.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        
        # All the documents will be uploaded in the middleware itself
        # This is just to return the uploaded documents info

        documents = []
        for key, value in request.TENANT_DOCUMENTS.items():
            if isinstance(value, list):
                documents.extend(value)
            else:
                documents.append(value)        

        serializer = DocumentSerializer(documents, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
# create a get view for document configuration using simple function based view, open to all users
@require_http_methods(["GET"])
@csrf_exempt
def document_config_view(request):
    """
    GET: Retrieve document configuration such as size limits, allowed types, etc.
    """
    from django.http import JsonResponse
    from django.conf import settings

    config = settings.FILE_CATEGORIES

    return JsonResponse(config)


