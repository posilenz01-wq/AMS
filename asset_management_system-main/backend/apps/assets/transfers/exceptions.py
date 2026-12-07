"""
Custom exceptions for asset transfers.
"""

from django.core.exceptions import ValidationError as DjangoValidationError


class TransferValidationError(DjangoValidationError):
    """
    Exception raised when a transfer request fails validation.
    
    This exception includes detailed validation errors to provide
    meaningful feedback to the user.
    """
    
    def __init__(self, message, validation_errors=None, code=None):
        """
        Initialize the exception with validation errors.
        
        Args:
            message: The error message
            validation_errors: Dictionary of field-specific validation errors
            code: Optional error code
        """
        self.validation_errors = validation_errors or {}
        super().__init__(message, code=code, params={'errors': self.validation_errors})
    
    def __str__(self):
        """
        Return a string representation of the exception.
        
        If validation errors are present, include them in the string.
        """
        base_message = super().__str__()
        
        if not self.validation_errors:
            return base_message
        
        # Format validation errors for better readability
        error_details = []
        for field, error_msg in self.validation_errors.items():
            if isinstance(error_msg, list):
                error_details.append(f"{field}: {', '.join(error_msg)}")
            else:
                error_details.append(f"{field}: {error_msg}")
        
        return f"{base_message} - {'; '.join(error_details)}"