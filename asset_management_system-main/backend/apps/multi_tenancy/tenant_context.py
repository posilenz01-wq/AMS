# import threading
from contextlib import contextmanager
from apps.core.company_context import _company_context

# Thread-local storage for tenant context
# _tenant_context = threading.local()    # Thread context for tenant will be derived from company context

def get_current_tenant_id():
    """
    Get the current tenant ID from the thread-local storage.
    
    Returns:
        str or None: The current tenant ID or None if not set.
    """
    return getattr(_company_context, 'tenant_id', None)


def set_current_tenant_id(tenant_id):
    """
    Set the current tenant ID in the thread-local storage.
    
    Args:
        tenant_id (str): The tenant ID to set.
    """
    _company_context.tenant_id = str(tenant_id)
    _company_context.company_id = str(tenant_id)


def clear_current_tenant_id():
    """
    Clear the current tenant ID from the thread-local storage.
    """
    if hasattr(_company_context, 'tenant_id'):
        delattr(_company_context, 'tenant_id')
    if hasattr(_company_context, 'company_id'):
        delattr(_company_context, 'company_id')


def get_current_tenant_db_alias():
    """
    Get the current tenant database alias from the thread-local storage.

    Returns:
        str or None: The current tenant database alias or None if not set.
    """

    from apps.multi_tenancy.helper import get_tenant_db_alias

    tenant_id = get_current_tenant_id()
    if tenant_id:
        return get_tenant_db_alias(tenant_id)
    
    raise ValueError("Tenant ID is not set in the current context.")


@contextmanager
def tenant_context(tenant_id):
    """
    Context manager for setting the current tenant ID.
    
    Args:
        tenant_id (str): The tenant ID to set.
    
    Yeilds:
        str: The tenant ID that was set.
    """
    previous_tenant_id = get_current_tenant_id()
    try:
        set_current_tenant_id(tenant_id)
        yield tenant_id
    finally:
        if previous_tenant_id is not None:
            set_current_tenant_id(previous_tenant_id)
        else:
            clear_current_tenant_id()
    