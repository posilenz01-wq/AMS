from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10  # default
    page_size_query_param = 'limit'
    max_page_size = 100
    paginate_query_param = 'paginate'

    def paginate_queryset(self, queryset, request, view=None):
        if request.query_params.get(self.paginate_query_param, 'true').lower() == 'false':
            self.count = queryset.count()
            return list(queryset)
        
        # Check if requested limit exceeds max_page_size when pagination is enabled
        requested_limit = request.query_params.get(self.page_size_query_param)
        if requested_limit:
            try:
                limit_value = int(requested_limit)
                if limit_value > self.max_page_size:
                    raise ValidationError(
                        f"Requested limit ({limit_value}) exceeds maximum allowed page size ({self.max_page_size}). "
                    )
            except ValueError:
                # Invalid limit value, let parent class handle it
                pass
        
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        """
        Return paginated or unpaginated response based on the queryset
        """
        if not hasattr(self, 'page'):
            # Return unpaginated response
            return Response({
                'count': self.count,
                'limit': None,
                'next': None,
                'previous': None,
                'results': data
            })
        
        # Return paginated response
        return Response({
            'count': self.page.paginator.count,
            'limit': self.page.paginator.per_page,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        })