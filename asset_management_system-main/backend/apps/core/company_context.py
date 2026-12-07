"""
Company context management for the Asset Management System.
"""

import threading
from contextlib import contextmanager

# Thread-local storage for company context
_company_context = threading.local()


def get_current_company_id():
    """
    Get the current company ID from the thread-local storage.
    
    Returns:
        UUID or None: The current company ID or None if not set.
    """
    return getattr(_company_context, 'company_id', None)


def set_current_company_id(company_id):
    """
    Set the current company ID in the thread-local storage.
    
    Args:
        company_id (UUID): The company ID to set.
    """
    _company_context.company_id = str(company_id)
    _company_context.tenant_id = str(company_id)


def clear_current_company_id():
    """
    Clear the current company ID from the thread-local storage.
    """
    if hasattr(_company_context, 'company_id'):
        delattr(_company_context, 'company_id')
    if hasattr(_company_context, 'tenant_id'):
        delattr(_company_context, 'tenant_id')


@contextmanager
def company_context(company_id):
    """
    Context manager for setting the current company ID.
    
    Args:
        company_id (UUID): The company ID to set.
        
    Yields:
        UUID: The company ID that was set.
    """
    previous_company_id = get_current_company_id()
    try:
        set_current_company_id(company_id)
        yield company_id
    finally:
        if previous_company_id is not None:
            set_current_company_id(previous_company_id)
        else:
            clear_current_company_id()