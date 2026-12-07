"""
Serializers for the RFID Edge Application API.

This module defines serializers for authentication and configuration endpoints.
"""

from rest_framework import serializers
from django.utils.translation import gettext_lazy as _


class EdgeAppAuthenticationSerializer(serializers.Serializer):
    """Serializer for edge application authentication."""
    
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, style={'input_type': 'password'})
    device_id = serializers.CharField(required=True)


class EdgeAppAuthResponseSerializer(serializers.Serializer):
    """Serializer for edge application authentication response."""
    
    token = serializers.CharField()
    organization_id = serializers.CharField()
    expires_at = serializers.DateTimeField()

