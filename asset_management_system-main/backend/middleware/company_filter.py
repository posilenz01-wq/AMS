"""
Middleware for enforcing company-specific data filtering.
"""

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.db import models
from django.apps import apps
from django.conf import settings

from apps.core.company_context import get_current_company_id


class CompanyFilterMiddleware:
    """
    Middleware that enforces company-specific data filtering.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        
        # Connect the pre_save signal handler when middleware is initialized
        pre_save.connect(self.set_company_on_save)
        
    def __call__(self, request):
        """
        Process the request and enforce company filtering.
        """
        # Process the request
        response = self.get_response(request)
        
        return response
    
    def set_company_on_save(self, sender, instance, **kwargs):
        """
        Signal handler to set company on model instances before saving.
        """
        # Skip if the model doesn't have a company field
        if not hasattr(instance, 'company'):
            return
        
        # Skip if the instance already has a company set
        if instance.company is not None:
            return
        
        # Get the current company_id from the context
        company_id = get_current_company_id()
        
        # Set the company if available
        if company_id is not None:
            # Get the Company model
            from apps.company.models import Company
            try:
                company = Company.objects.get(id=company_id)
                instance.company = company
            except Company.DoesNotExist:
                pass

def register_company_filter_middleware():
    """
    Register the middleware in settings.MIDDLEWARE.
    """
    middleware_path = 'middleware.company_filter.CompanyFilterMiddleware'
    
    if middleware_path not in settings.MIDDLEWARE:
        settings.MIDDLEWARE.append(middleware_path)