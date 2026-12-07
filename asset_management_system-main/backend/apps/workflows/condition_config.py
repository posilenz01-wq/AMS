"""
Condition-specific configuration for workflow templates.

This module defines the mapping between field types and their corresponding
values, operators, and validation rules.
"""

from django.utils.translation import gettext_lazy as _

class FieldType:
    """
    Enum-like class for field types in the workflow condition system.
    """
    DROPDOWN = 'dropdown'
    TEXT = 'text'
    NUMBER = 'number'
    DATE = 'date'
    BOOLEAN = 'boolean'
    # Multi-select Dropdown
    MULTI_DROPDOWN = 'multi_dropdown'
