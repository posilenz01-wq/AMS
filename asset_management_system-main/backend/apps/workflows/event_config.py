"""
Event-specific configuration for workflow templates.

This module defines the mapping between event types and their corresponding
handlers, database operations, and validation rules.
"""

from django.utils.translation import gettext_lazy as _
from .enums import EventType


class EventConfig:
    """
    Configuration for event-specific settings in workflow templates.
    """
    
    # Define event handlers for each event type
    EVENT_HANDLERS = {
        EventType.CREATE: 'handle_add_event',
        EventType.UPDATE: 'handle_update_event',
        EventType.DELETE: 'handle_delete_event',
    }
    
    # Map events to corresponding database operations
    EVENT_DB_OPERATIONS = {
        EventType.CREATE: 'create',
        EventType.UPDATE: 'update',
        EventType.DELETE: 'delete',
    }
    
    # Define validation rules for each event type
    EVENT_VALIDATION_RULES = {
        EventType.CREATE: {
            'required_fields': True,
            'check_duplicates': True,
            'validate_references': True,
        },
        EventType.UPDATE: {
            'required_fields': False,
            'check_existence': True,
            'validate_references': True,
        },
        EventType.DELETE: {
            'check_existence': True,
            'check_dependencies': True,
        },
    }
    
    @classmethod
    def get_handler_for_event(cls, event_type):
        """
        Get the handler function name for an event type.
        
        Args:
            event_type: The event type.
            
        Returns:
            str: The handler function name.
            
        Raises:
            KeyError: If the event type is not found in the mapping.
        """
        return cls.EVENT_HANDLERS.get(event_type)
    
    @classmethod
    def get_db_operation_for_event(cls, event_type):
        """
        Get the database operation for an event type.
        
        Args:
            event_type: The event type.
            
        Returns:
            str: The database operation.
            
        Raises:
            KeyError: If the event type is not found in the mapping.
        """
        return cls.EVENT_DB_OPERATIONS.get(event_type)
    
    @classmethod
    def get_validation_rules_for_event(cls, event_type):
        """
        Get the validation rules for an event type.
        
        Args:
            event_type: The event type.
            
        Returns:
            dict: The validation rules for the event type.
            
        Raises:
            KeyError: If the event type is not found in the mapping.
        """
        return cls.EVENT_VALIDATION_RULES.get(event_type, {})
    
    @classmethod
    def get_event_description(cls, event_type):
        """
        Get a description for an event type.
        
        Args:
            event_type: The event type.
            
        Returns:
            str: A description of the event type.
        """
        descriptions = {
            EventType.CREATE: _("Triggered when a new record is being created."),
            EventType.UPDATE: _("Triggered when an existing record is being modified."),
            EventType.DELETE: _("Triggered when a record is being deleted."),
        }
        
        return descriptions.get(event_type, "")