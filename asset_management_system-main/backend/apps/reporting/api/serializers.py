"""
Serializers for the reporting API.
"""

from rest_framework import serializers


class ReportCategorySerializer(serializers.Serializer):
    """
    Serializer for report categories.
    """
    id = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    icon = serializers.CharField()


class ReportTypeSerializer(serializers.Serializer):
    """
    Serializer for report types.
    """
    id = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    category = serializers.CharField()
    chart_type = serializers.CharField()
    fields = serializers.ListField(child=serializers.CharField())


class ReportDataSerializer(serializers.Serializer):
    """
    Serializer for report data.
    """
    report_type = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField()
    chart_type = serializers.CharField()
    data = serializers.JSONField()
    timestamp = serializers.DateTimeField()
    filters = serializers.JSONField(required=False)