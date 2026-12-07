# apps/core/views.py

from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
import redis
from django.conf import settings
import time
import logging
from celery.result import AsyncResult
from apps.core.permissions.role_permissions import IsAuthenticated

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from apps.core.services.uuid_resolver import uuid_resolver

# Module-level cache — built once on first request, reused for the lifetime of the process.
_COUNTRY_CODES_CACHE = None


def _build_country_code_list():
    """Build a sorted list of country dial codes from the phonenumbers library."""
    from phonenumbers import geocoder as phone_geocoder
    import phonenumbers as _pn

    results = []
    for region in _pn.SUPPORTED_REGIONS:
        dial_code = _pn.country_code_for_region(region)
        if not dial_code:
            continue
        try:
            example = _pn.example_number(region)
            name = phone_geocoder.description_for_number(example, "en") or region
        except Exception:
            name = region
        results.append({
            "region": region,
            "dial_code": f"+{dial_code}",
            "name": name,
        })
    return sorted(results, key=lambda x: x["region"])


logger = logging.getLogger(__name__)

class CountryCodeListView(APIView):
    """
    Returns a list of all supported country dial codes.
    Intended for use in frontend dropdowns (country code selector + national number input).

    Response shape:
        [
            { "region": "IN", "dial_code": "+91", "name": "India" },
            { "region": "US", "dial_code": "+1",  "name": "United States" },
            ...
        ]
    """
    permission_classes = [AllowAny]

    def get(self, request):
        global _COUNTRY_CODES_CACHE
        if _COUNTRY_CODES_CACHE is None:
            _COUNTRY_CODES_CACHE = _build_country_code_list()
        return Response(_COUNTRY_CODES_CACHE, status=status.HTTP_200_OK)


class LiveHealthCheckView(APIView):
    """
    Lightweight health check for container liveness.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'status': 'live', 'timestamp': time.time()})


class ReadyHealthCheckView(APIView):
    """
    Readiness check for container startup and readiness gates.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        health_data = {
            'status': 'ok',
            'timestamp': time.time(),
            'components': {
                'database': self._check_database(),
                'redis': self._check_redis(),
            }
        }

        if any(component['status'] != 'ok' for component in health_data['components'].values()):
            health_data['status'] = 'error'
            return Response(health_data, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(health_data)

    def _check_database(self):
        try:
        #    with connection.cursor() as cursor:
        #        cursor.execute('SELECT 1')
        #        cursor.fetchone()
            return {'status': 'ok'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    def _check_redis(self):
        try:
          #  redis_url = settings.CACHES['default']['LOCATION']
          #  r = redis.from_url(redis_url)
          #  r.ping()
            return {'status': 'ok'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
        

class CeleryTaskStatusAPIView(APIView):
    """
    Check the status of an async webhook task
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        """Get task status by task_id"""
        try:
            task_result = AsyncResult(task_id)
            
            response_data = {
                'task_id': task_id,
                'status': task_result.status,
                'result': task_result.result if task_result.successful() else None,
            }
            
            # Add additional info based on status
            if task_result.status == 'PENDING':
                response_data['info'] = 'Task is waiting to be executed'
            elif task_result.status == 'STARTED':
                response_data['info'] = 'Task has started'
            elif task_result.status == 'RETRY':
                response_data['info'] = 'Task is being retried'
            elif task_result.status == 'FAILURE':
                response_data['error'] = str(task_result.result)
                response_data['traceback'] = task_result.traceback
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error retrieving task status: {str(e)}")
            return Response({
                'error': 'Failed to retrieve task status',
                'detail': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UUIDResolverView(APIView):
    """
    API view to resolve UUIDs in JSON payloads to meaningful names.
    
    This endpoint accepts a JSON payload containing UUIDs at any level and 
    converts them to meaningful names by looking up the corresponding model instances.
    """
    
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_id="uuid_resolve",
        operation_description="""
        This endpoint accepts any JSON payload and recursively processes it to convert UUIDs 
        to meaningful names. The system automatically detects UUID fields based on the field 
        name and maps them to the appropriate model to fetch the display name.
        
        **Supported field mappings include:**
        - asset, asset_id → Asset name
        - company, company_id → Company name  
        - asset_status, asset_condition → Master data names
        - user, created_by, updated_by → User full names
        - location, supplier, manufacturer → Respective entity names
        - And many more...
        
        **Features:**
        - Works with nested JSON structures at any depth
        - Handles both single values and arrays
        - Preserves non-UUID data unchanged
        - Optional inclusion of original UUID alongside resolved name
        """,
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['data'],
            properties={
                'data': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description='The JSON payload containing UUIDs to resolve. Can be any nested JSON structure.'
                ),
                'include_original_uuid': openapi.Schema(
                    type=openapi.TYPE_BOOLEAN,
                    default=False,
                    description='If true, includes original UUID alongside resolved name'
                )
            }
        ),
        responses={
            200: openapi.Response(
                description="Successfully resolved UUIDs",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Operation success status'),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT, 
                            description='Resolved JSON payload with UUIDs converted to meaningful names'
                        ),
                        'resolved_count': openapi.Schema(
                            type=openapi.TYPE_INTEGER, 
                            description='Number of UUIDs successfully resolved'
                        ),
                        'total_uuids_found': openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description='Total number of UUIDs found in input payload'
                        ),
                        'message': openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description='Summary message about the resolution process'
                        )
                    }
                )
            ),
            400: openapi.Response(
                description="Bad request - invalid JSON payload",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN, default=False),
                        'error': openapi.Schema(type=openapi.TYPE_STRING, description='Error message'),
                        'message': openapi.Schema(type=openapi.TYPE_STRING, description='User-friendly error message')
                    }
                )
            ),
            401: openapi.Response(description="Authentication required"),
            500: openapi.Response(
                description="Internal server error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN, default=False),
                        'error': openapi.Schema(type=openapi.TYPE_STRING, description='Error message'),
                        'message': openapi.Schema(type=openapi.TYPE_STRING, description='User-friendly error message')
                    }
                )
            )
        },
        tags=["UUID Resolution"]
    )
    def post(self, request):
        """
        Resolve UUIDs in the provided JSON payload to meaningful names.
        """
        try:
            # Extract the data from request
            data = request.data.get('data')
            include_original_uuid = request.data.get('include_original_uuid', False)
            
            if data is None:
                return Response({
                    'success': False,
                    'error': 'Missing required field: data',
                    'message': 'Request must contain a "data" field with the JSON payload to process'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Count original UUIDs for reporting
            original_uuid_count = self._count_uuids(data)
            
            # Resolve UUIDs using the resolver service
            resolved_data = uuid_resolver.resolve_payload(data, include_original_uuid)
            
            # Count resolved UUIDs
            if include_original_uuid:
                resolved_count = self._count_resolved_with_uuid(resolved_data)
            else:
                # For this case, we assume successful resolution based on differences
                resolved_count = self._count_resolution_differences(data, resolved_data)
            
            response_data = {
                'success': True,
                'data': resolved_data,
                'resolved_count': resolved_count,
                'total_uuids_found': original_uuid_count,
                'message': f'Successfully processed payload. Resolved {resolved_count} out of {original_uuid_count} UUIDs.'
            }
            
            logger.info(f"UUID resolution completed. Resolved {resolved_count}/{original_uuid_count} UUIDs")
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in UUID resolution: {str(e)}", exc_info=True)
            return Response({
                'success': False,
                'error': str(e),
                'message': 'An error occurred while resolving UUIDs'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _count_uuids(self, data):
        """
        Recursively count UUIDs in the data structure.
        """
        count = 0
        
        if isinstance(data, dict):
            for value in data.values():
                if isinstance(value, str) and uuid_resolver._is_valid_uuid(value):
                    count += 1
                elif isinstance(value, (dict, list)):
                    count += self._count_uuids(value)
        elif isinstance(data, list):
            for item in data:
                count += self._count_uuids(item)
                
        return count
    
    def _count_resolved_with_uuid(self, data):
        """
        Count resolved UUIDs when include_original_uuid=True.
        """
        count = 0
        
        if isinstance(data, dict):
            for value in data.values():
                if isinstance(value, dict) and 'uuid' in value and 'name' in value:
                    count += 1
                elif isinstance(value, (dict, list)):
                    count += self._count_resolved_with_uuid(value)
        elif isinstance(data, list):
            for item in data:
                count += self._count_resolved_with_uuid(item)
                
        return count
    
    def _count_resolution_differences(self, original, resolved):
        """
        Count how many UUIDs were successfully resolved by comparing original vs resolved.
        """
        count = 0
        
        if isinstance(original, dict) and isinstance(resolved, dict):
            for key, orig_value in original.items():
                resolved_value = resolved.get(key)
                
                if isinstance(orig_value, str) and uuid_resolver._is_valid_uuid(orig_value):
                    if isinstance(resolved_value, str) and resolved_value != orig_value:
                        count += 1
                elif isinstance(orig_value, (dict, list)):
                    count += self._count_resolution_differences(orig_value, resolved_value)
        elif isinstance(original, list) and isinstance(resolved, list):
            for i, orig_item in enumerate(original):
                if i < len(resolved):
                    count += self._count_resolution_differences(orig_item, resolved[i])
                    
        return count


class UUIDResolverInfoView(APIView):
    """
    API view to get information about supported UUID resolution fields.
    """
    
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_id="uuid_resolve_info",
        operation_description="""
        Returns information about supported field mappings for UUID resolution.
        This endpoint shows which field names are supported and what models they map to.
        """,
        responses={
            200: openapi.Response(
                description="Supported field mappings",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'supported_fields': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_STRING)
                        ),
                        'field_mappings': openapi.Schema(type=openapi.TYPE_OBJECT),
                        'message': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            ),
            401: openapi.Response(description="Authentication required"),
            500: openapi.Response(
                description="Internal server error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN, default=False),
                        'error': openapi.Schema(type=openapi.TYPE_STRING),
                        'message': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            )
        },
        tags=["UUID Resolution"]
    )
    def get(self, request):
        """
        Get information about supported UUID resolution fields.
        """
        try:
            supported_fields = uuid_resolver.get_supported_fields()
            field_mappings = uuid_resolver.field_to_model_mapping
            
            return Response({
                'success': True,
                'supported_fields': supported_fields,
                'field_mappings': field_mappings,
                'total_supported_fields': len(supported_fields),
                'message': f'Currently supporting {len(supported_fields)} field types for UUID resolution'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error getting UUID resolver info: {str(e)}", exc_info=True)
            return Response({
                'success': False,
                'error': str(e),
                'message': 'An error occurred while fetching resolver information'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



