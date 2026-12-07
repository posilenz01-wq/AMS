from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
from .models import Transaction
from apps.assets.serializers import AssetSerializer
from apps.transactions.models import TransactionType
from apps.assets.models import Asset



class TransactionTypeSerializer(serializers.ModelSerializer):
    """
    Serializer for TransactionType model.
    """

    created_by_username = serializers.ReadOnlyField(source="created_by.username")
    updated_by_username = serializers.ReadOnlyField(source="updated_by.username")

    class Meta:
        model = TransactionType
        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_username",
            "updated_by",
            "updated_by_username",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_username",
            "updated_by_username",
        ]

    def validate_name(self, value):
        """
        Validate that the name is not empty and is unique.
        """
        if not value.strip():
            raise serializers.ValidationError(
                _("Transaction type name cannot be empty.")
            )

        # Check for uniqueness when creating a new transaction type
        if self.instance is None:
            if TransactionType.objects.filter(name__iexact=value).exists():
                raise serializers.ValidationError(
                    _("A transaction type with this name already exists.")
                )
        # Check for uniqueness when updating an existing transaction type
        else:
            if (
                TransactionType.objects.filter(name__iexact=value)
                .exclude(pk=self.instance.pk)
                .exists()
            ):
                raise serializers.ValidationError(
                    _("A transaction type with this name already exists.")
                )

        return value

    def create(self, validated_data):
        """
        Create a new transaction type with the current user as created_by.
        """
        user = self.context["request"].user
        validated_data["created_by"] = user
        validated_data["updated_by"] = user

        return TransactionType.objects.create(**validated_data)

    def update(self, instance, validated_data):
        """
        Update a transaction type with the current user as updated_by.
        """
        user = self.context["request"].user
        validated_data["updated_by"] = user

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance


class TransactionSerializer(serializers.ModelSerializer):
    """
    Serializer for Transaction model.
    """

    transaction_type_details = TransactionTypeSerializer(
        source="transaction_type", read_only=True
    )
    related_asset_details = serializers.SerializerMethodField()
    created_by_username = serializers.ReadOnlyField(source="created_by.username")
    updated_by_username = serializers.ReadOnlyField(source="updated_by.username")

    class Meta:
        model = Transaction
        fields = [
            "id",
            "transaction_type",
            "transaction_type_details",
            "amount",
            "date",
            "description",
            "related_asset",
            "related_asset_details",
            "status",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_username",
            "updated_by",
            "updated_by_username",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_username",
            "updated_by_username",
        ]

    def get_related_asset_details(self, obj):
        """
        Get serialized details of the related asset.
        """
        # Return minimal asset details to avoid circular imports
        asset = obj.related_asset
        return {
            "id": asset.id,
            "asset_tag": asset.asset_tag,
            "asset_name": asset.asset_name,
        }

    def validate_amount(self, value):
        """
        Validate that the amount is non-negative.
        """
        if value < 0:
            raise serializers.ValidationError(
                _("Transaction amount cannot be negative.")
            )
        return value

    def validate_transaction_type(self, value):
        """
        Validate that the transaction type is active.
        """
        if not value.is_active:
            raise serializers.ValidationError(_("This transaction type is not active."))
        return value

    def validate_related_asset(self, value):
        """
        Validate that the related asset exists and is active.
        """
        try:
            asset = Asset.objects.get(pk=value.pk)
            if not asset:
                raise serializers.ValidationError(
                    _("The selected asset is does not exist.")
                )
            return value
        except Asset.DoesNotExist:
            raise serializers.ValidationError(_("The selected asset does not exist."))

    def validate(self, data):
        """
        Perform additional cross-field validations.
        """
        # Add any cross-field validations here
        return data

    def create(self, validated_data):
        """
        Create a new transaction with the current user as created_by.
        """
        user = self.context["request"].user
        validated_data["created_by"] = user
        validated_data["updated_by"] = user

        # Create the transaction
        transaction = Transaction.objects.create(**validated_data)

        # Here you could add business logic for different transaction types
        # For example, if it's an asset transfer, update the asset's location

        return transaction

    def update(self, instance, validated_data):
        """
        Update a transaction with the current user as updated_by.
        """
        user = self.context["request"].user
        validated_data["updated_by"] = user

        # Update the transaction fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        # Here you could add business logic for different transaction types
        # For example, if status changed to completed, perform additional actions

        return instance
