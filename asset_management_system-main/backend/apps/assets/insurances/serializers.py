from rest_framework import serializers
from apps.assets.insurances.models import AssetInsurance

class AssetInsuranceSerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetInsurance model.
    """

    class Meta:
        model = AssetInsurance
        fields = [
            "id",
            "asset",
            "insurance_provider",
            "insurance_from",
            "insurance_to",
            "insurance_cost",
            "claims_value",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new AssetInsurance instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create asset insurance instance
        insurance = AssetInsurance.objects.create(**validated_data)

        return insurance


