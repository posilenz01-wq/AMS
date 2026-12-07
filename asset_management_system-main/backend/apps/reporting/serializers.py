"""
Serializers for the reporting app.
"""
from rest_framework import serializers
from .models import DashboardChartConfig


class DashboardChartConfigSerializer(serializers.ModelSerializer):
    """
    Serializer for dashboard chart configuration.
    """

    class Meta:
        model = DashboardChartConfig
        fields = [
            "id",
            "chart_type",
            "display_name",
            "description",
            "required_permission",
            "default_visible",
            "chart_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class DashboardConfigSerializer(serializers.Serializer):
    """
    Serializer for dashboard configuration response.
    """

    allowed_charts = serializers.ListField(
        help_text="List of chart types the user is allowed to view",
    )
    refresh_interval = serializers.IntegerField(
        help_text="Auto-refresh interval in seconds"
    )
    default_layout = serializers.CharField(
        help_text="Default layout type (grid or list)"
    )
    allowed_metrics = serializers.ListField(
        help_text="List of metrics the user is allowed to view",
    )


class ChartDataSerializer(serializers.Serializer):
    """
    Serializer for chart data response.
    """

    chart = serializers.CharField(help_text="Chart identifier", required=False)
    chart_type = serializers.CharField(help_text="Type of chart", required=False)
    last_updated = serializers.DateTimeField(help_text="Last data update timestamp")
    chart_data = serializers.JSONField(help_text="Chart data")
