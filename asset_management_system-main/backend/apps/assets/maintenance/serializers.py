from rest_framework import serializers
from apps.assets.maintenance.models import AssetMaintenanceHistory


class AssetMaintenanceHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetMaintenanceHistory model.
    """

    class Meta:
        model = AssetMaintenanceHistory
        fields = [
            "id",
            "asset",
            "planned_date",
            "actual_date",
            "maintenance_cost",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new AssetMaintenanceHistory instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create asset maintenance history instance
        maintenance_history = AssetMaintenanceHistory.objects.create(**validated_data)

        return maintenance_history


