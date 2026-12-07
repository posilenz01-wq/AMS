from rest_framework import serializers
from apps.assets.repairs.models import AssetRepairHistory

class AssetRepairHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetRepairHistory model.
    """

    class Meta:
        model = AssetRepairHistory
        fields = [
            "id",
            "asset",
            "repair_date",
            "ready_date",
            "parts_replaced",
            "repair_cost",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new AssetRepairHistory instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create asset repair history instance
        repair_history = AssetRepairHistory.objects.create(**validated_data)

        return repair_history

