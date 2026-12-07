"""
Enhanced Swagger schema generator for better request body documentation.
"""

from drf_yasg.generators import OpenAPISchemaGenerator
from drf_yasg.inspectors import SwaggerAutoSchema
from drf_yasg import openapi


class EnhancedSwaggerAutoSchema(SwaggerAutoSchema):
    """
    Enhanced Swagger auto schema that ensures request bodies are properly documented.
    """
    
    def get_request_body_parameters(self, consumes):
        """
        Override to ensure request body parameters are properly documented.
        
        Args:
            consumes: The content types that the API can consume.
            
        Returns:
            list: The request body parameters.
        """
        parameters = super().get_request_body_parameters(consumes)
        
        # If there are no parameters and this is a POST/PUT/PATCH method, add a default parameter
        if not parameters and self.method in ['POST', 'PUT', 'PATCH']:
            # Check if there's a serializer_class on the view
            serializer = self.get_request_serializer()
            
            if serializer:
                # Use the serializer to generate the schema
                schema = self.serializer_to_schema(serializer)
            else:
                # Create a default schema based on the method
                if self.method == 'POST':
                    schema = openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(
                                type=openapi.TYPE_STRING,
                                description='Name (required for most POST operations)'
                            ),
                            'description': openapi.Schema(
                                type=openapi.TYPE_STRING,
                                description='Description (optional for most operations)'
                            )
                        },
                        required=['name']
                    )
                else:
                    schema = openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(
                                type=openapi.TYPE_STRING,
                                description='Name'
                            ),
                            'description': openapi.Schema(
                                type=openapi.TYPE_STRING,
                                description='Description'
                            )
                        }
                    )
            
            # Add the parameter
            parameters.append(openapi.Parameter(
                name='body',
                in_=openapi.IN_BODY,
                required=True,
                schema=schema
            ))
        
        return parameters


class EnhancedOpenAPISchemaGenerator(OpenAPISchemaGenerator):
    """
    Enhanced schema generator that uses the EnhancedSwaggerAutoSchema.
    """
    
    def get_schema(self, request=None, public=False):
        """
        Generate the OpenAPI schema with enhanced request body documentation.
        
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