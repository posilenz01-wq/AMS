# tenants/transaction.py
"""
Tenant-aware transaction wrapper.

This module provides a drop-in replacement for django.db.transaction.atomic
that automatically uses the current tenant's database from thread-local context.

IMPORTANT RULES FOR DEVELOPERS:
1. Never manually switch tenant context mid-request after entering a transaction
2. Each request should operate on exactly ONE tenant database
3. If you need cross-tenant operations, use explicit `using` parameter

Example:
    from tenants.transaction import atomic
    
    # Automatically uses current tenant's database
    @atomic()
    def my_view(request):
        User.objects.create(...)
    
    # Or as context manager
    def another_view(request):
        with atomic():
            Order.objects.create(...)
    
    # Explicit database override
    @atomic(using='tenant_specific')
    def admin_operation():
        pass
"""

from django.db.transaction import Atomic, on_commit
import contextvars

from apps.multi_tenancy.tenant_context import (
    get_current_tenant_db_alias
)


def atomic(using=None, savepoint=True, durable=False):
    """
    Tenant-aware atomic transaction decorator/context manager.
    
    This is a drop-in replacement for django.db.transaction.atomic that
    automatically resolves to the current tenant's database if 'using' is None.
    
    Internally uses Django's Atomic class unchanged - we only wrap the function
    to resolve the database alias from thread-local context.
    
    Args:
        using: Database alias. If None, uses current tenant's database from context.
        savepoint: If True, create savepoint for nested transactions (default: True)
        durable: If True, ensure this is outermost transaction (default: False)
    
    Returns:
        Atomic: Django's Atomic instance configured for tenant database
    
    Usage:
        # As decorator with auto tenant resolution
        @atomic()
        def my_function():
            pass
        
        # As decorator - bare (without parentheses)
        @atomic
        def another_function():
            pass
        
        # As context manager
        with atomic():
            pass
        
        # With explicit database override
        @atomic(using='specific_tenant')
        def admin_function():
            pass
        
        # Disable savepoints for performance
        @atomic(savepoint=False)
        def bulk_operation():
            pass
        
        # Ensure outermost transaction
        @atomic(durable=True)
        def critical_operation():
            pass
    
    Notes:
        - This function is thread-safe and async-safe
        - Nested atomic() calls create savepoints by default
        - The tenant context must be set before entering the transaction
        - Do not switch tenant context while inside an atomic block
    """
    # Handle bare decorator: @atomic (without parentheses)
    # In this case, 'using' is actually the decorated function
    if callable(using):
        from functools import wraps
        decorated_func = using
        # #-------------------Backup Code-------------------
        # # Get tenant DB and apply Django's Atomic
        # tenant_db = get_current_tenant_db_alias()
        # return Atomic(tenant_db, savepoint, durable)(decorated_func)
        # #-------------------Backup Code-------------------

        # IMPORTANT: Don't resolve tenant DB here (happens at import time!)
        # Instead, wrap the function and resolve DB at CALL time
        @wraps(decorated_func)
        def wrapper(*args, **kwargs):
            # Resolve tenant DB when function is actually called
            tenant_db = get_current_tenant_db_alias()
            with Atomic(tenant_db, savepoint, durable):
                return decorated_func(*args, **kwargs)
        
        return wrapper
    
    # Normal usage: @atomic() or with atomic():
    # If using is None, resolve from tenant context
    if using is None:
        using = get_current_tenant_db_alias()

    # Return Django's Atomic class unchanged - just with resolved 'using'
    return Atomic(using, savepoint, durable)


def _non_atomic_requests(view, using):
    """
    Internal helper to mark a view as non-atomic for a specific database.
    
    This adds the database alias to the view's _non_atomic_requests set,
    which Django uses to skip wrapping the view in a transaction.
    
    Args:
        view: The view function to mark
        using: Database alias to exclude from atomic wrapping
    
    Returns:
        The view function with _non_atomic_requests attribute set
    """
    try:
        view._non_atomic_requests.add(using)
    except AttributeError:
        view._non_atomic_requests = {using}
    return view


def non_atomic_requests(using=None):
    """
    Decorator to disable atomic requests for a view on the tenant database.
    
    By default, Django wraps each request in a transaction. This decorator
    disables that behavior for the current tenant's database.
    
    Useful for:
    - Read-only views that don't need transaction overhead
    - Long-running operations where you want manual transaction control
    - Views that handle their own transactions
    
    Args:
        using: Database alias. If None, uses current tenant's database.
    
    Usage:
        # Bare decorator - disables atomic for tenant DB
        @non_atomic_requests
        def my_view(request):
            pass
        
        # With parentheses - disables atomic for tenant DB
        @non_atomic_requests()
        def another_view(request):
            pass
        
        # Explicit database
        @non_atomic_requests(using='tenant_123')
        def specific_view(request):
            pass
    
    Note:
        Even with this decorator, you can still use @atomic() manually
        within your view for specific operations.
    
    Example:
        @non_atomic_requests()
        def long_running_view(request):
            # No automatic transaction wrapping
            
            # But you can still use manual transactions
            with atomic():
                # This part is atomic
                User.objects.create(...)
            
            # This part is not
            generate_large_report()
    """
    # CASE 1: Bare decorator @non_atomic_requests
    if callable(using):
        view_func = using
        # Resolve tenant DB at decoration time
        # Note: For views, this is usually fine because middleware
        # hasn't run yet, so we'll use the setting from ATOMIC_REQUESTS
        tenant_db = get_current_tenant_db_alias()
        return _non_atomic_requests(view_func, tenant_db)
    
    # CASE 2: Normal usage @non_atomic_requests() or with args
    else:
        # Resolve tenant DB if not specified
        if using is None:
            using = get_current_tenant_db_alias()

        # Return a decorator function
        return lambda view: _non_atomic_requests(view, using)


# Export for convenience - can be used as: from apps.multi_tenancy.transaction import *
__all__ = [
    'atomic',
    'non_atomic_requests'
]