"""
Custom Swagger generator for handling errors gracefully.
"""

from drf_yasg.generators import OpenAPISchemaGenerator
from drf_yasg.inspectors import SwaggerAutoSchema


class SafeOpenAPISchemaGenerator(OpenAPISchemaGenerator):
    """
    Custom schema generator that handles errors gracefully.
    """

    def get_schema(self, request=None, public=False):
        """
        Generate the OpenAPI schema with error handling.

        Args:
            request: The request object.
            public: Whether the schema is public.

        Returns:
            dict: The OpenAPI schema.
        """
        try:
            return super().get_schema(request, public)
        except Exception as e:
            # Log the error but continue
            print(f"Error generating schema: {e}")
            # Return a minimal schema
            return self.get_minimal_schema()

    def get_minimal_schema(self):
        """
        Return a minimal schema when an error occurs.

        Returns:
            dict: A minimal OpenAPI schema.
        """
        return {
            "swagger": "2.0",
            "info": {
                "title": "Asset Management API",
                "description": "API documentation for the Asset Management System (Error in schema generation)",
                "version": "v1",
            },
            "paths": {},
            "definitions": {},
        }


class SafeSwaggerAutoSchema(SwaggerAutoSchema):
    """
    Custom schema generator that handles errors gracefully.
    """

    def get_operation(self, operation_keys=None):
        """
        Get the operation with error handling.

        Args:
            operation_keys: The operation keys.

        Returns:
            dict: The operation.
        """
        try:
            return super().get_operation(operation_keys)
        except Exception as e:
            # Log the error but continue
            print(f"Error generating operation schema: {e}")
            # Return a minimal operation
            return {
                "operationId": "error",
                "description": "Error generating schema for this operation",
                "responses": {"200": {"description": "Success"}},
            }
