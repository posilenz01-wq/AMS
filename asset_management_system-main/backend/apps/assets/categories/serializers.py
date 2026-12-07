from rest_framework import serializers
from apps.assets.categories.models import AssetCategory
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin
from apps.users.serializers import UserDropDownSerializer




class AssetCategorySerializer(BulkCreateModeMixin, CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetCategory model.
    """

    parent_category_detail = serializers.SerializerMethodField(read_only=True)
    child_count = serializers.SerializerMethodField(read_only=True)
    asset_count = serializers.SerializerMethodField(read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = AssetCategory
        fields = [
            "id",
            "company",
            "name",
            "description",
            "parent_category",
            "parent_category_detail",
            "category_hierarchy",
            "is_deleted",
            "default_depreciation_rate",
            "default_useful_life_years",
            "default_residual_value_percentage",
            "child_count",
            "asset_count",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
            "child_count",
            "asset_count",
            "category_hierarchy",
            "tree_id",
            "lft",
            "rght",
            "level",
        ]
        # 🔹 ONLY change: mark these fields as required
        extra_kwargs = {
            "name": {"required": True},
            "default_depreciation_rate": {"required": True},
            "default_useful_life_years": {"required": True},
            "default_residual_value_percentage": {"required": True},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()


    def validate_default_depreciation_rate(self, value):
        """Validate default depreciation rate."""
        if value is not None:
            if value < 0 or value > 100:
                raise serializers.ValidationError(
                    "Default depreciation rate must be between 0 and 100 percent."
                )
        return value

    def validate_default_residual_value_percentage(self, value):
        """Validate default residual value percentage."""
        if value is not None:
            if value < 0 or value > 100:
                raise serializers.ValidationError(
                    "Default residual value percentage must be between 0 and 100 percent."
                )
        return value

    def validate_default_useful_life_years(self, value):
        """Validate default useful life years."""
        if value is not None:
            if value <= 0:
                raise serializers.ValidationError(
                    "Default useful life years must be greater than 0."
                )
        return value

    def get_parent_category_detail(self, obj):
        """
        Get the parent category details.
        """
        if obj.parent_category:
            return {"id": str(obj.parent_category.id), "name": obj.parent_category.name}
        return None

    def get_child_count(self, obj):
        """
        Get the count of child categories.
        """
        return obj.child_categories.count()

    def get_asset_count(self, obj):
        """
        Get the count of assets in this category.
        """
        # This is a placeholder. In a real implementation, you would need to
        # update the Asset model to have a ForeignKey to AssetCategory
        # and then count the related assets.
        return 0

    def validate(self, data):
        """
        Validate the asset category data.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        # Check for circular reference when updating
        instance = getattr(self, "instance", None)
        parent_category = data.get("parent_category")

        # Check if name is unique within the company
        if "name" in data:
            name = data["name"]
            query = AssetCategory.objects.filter(name__iexact=name)
            if instance:
                query = query.exclude(id=instance.id)
            if query.exists():
                raise serializers.ValidationError({
                    "name": f"Asset category with name '{name}' already exists in this company"
                })

        if parent_category:
            # Cannot set self as parent
            if instance and instance.id == parent_category.id:
                raise serializers.ValidationError({"parent_category": "Category cannot be its own parent"})

            # Check for circular reference in hierarchy
            if instance:
                # Get all child categories
                child_categories = self._get_all_child_categories(instance)
                if parent_category.id in [child.id for child in child_categories]:
                    raise serializers.ValidationError({"parent_category":
                        "Circular reference detected in category hierarchy"
                    })

        return data

    def _get_all_child_categories(self, category):
        """
        Recursively get all child categories.
        """
        result = []
        children = category.child_categories.all()

        for child in children:
            result.append(child)
            result.extend(self._get_all_child_categories(child))

        return result

    def create(self, validated_data):
        """
        Create and return a new AssetCategory instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create asset category instance
        category = AssetCategory.objects.create(**validated_data)

        return category

    def update(self, instance, validated_data):
        """
        Update and return an existing AssetCategory instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance


class AssetCategoryMobileListSerializer(CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile: returns only id, asset_category_name,
    asset_category_parent_name and hierarchy (list from root -> current).
    """
    asset_category_name = serializers.CharField(source="name", read_only=True)
    asset_category_parent_name = serializers.SerializerMethodField(read_only=True)
    parent_category_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AssetCategory
        fields = [
            "id",
            "asset_category_name",
            "asset_category_parent_name",
            "parent_category_detail",
            "default_depreciation_rate",
            "default_useful_life_years",
            "default_residual_value_percentage",
            "description",
            "category_hierarchy",
        ]

    def get_asset_category_parent_name(self, obj):
        if obj.parent_category:
            return obj.parent_category.name
        return None

    def get_parent_category_detail(self, obj):
        """
        Return minimal parent category detail. Kept as a helper if you need
        a dict with id + name (similar to your example).
        """
        if obj.parent_category is None:
            return None
        parent = obj.parent_category
        return {"id": str(parent.id), "name": parent.name}


class AssetCategoryMobileDropDownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for dropdown list: returns only id and name.
    """
    has_child = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AssetCategory
        fields = ["id", "name", "parent_category","has_child"]

    def get_has_child(self, obj):
        """
        Get the count of child categories. No DB hit (Avoids N+1).
        """
        return obj.child_categories.count() > 0

class AssetCategoryWebDropDownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for dropdown list: returns only id and name.
    """

    class Meta:
        model = AssetCategory
        fields = ["id", "name", "parent_category"]

class AssetCategoryDepreciationSerializer(serializers.ModelSerializer):
    """
    Serializer for asset category depreciation parameters only.
    """
    
    class Meta:
        model = AssetCategory
        fields = [
            'id', 'name', 'default_depreciation_rate', 
            'default_useful_life_years', 'default_residual_value_percentage'
        ]
        read_only_fields = ['id', 'name']
    
    def validate_default_depreciation_rate(self, value):
        """Validate default depreciation rate."""
        if value is not None:
            if value < 0 or value > 100:
                raise serializers.ValidationError(
                    "Default depreciation rate must be between 0 and 100 percent."
                )
        return value
    
    def validate_default_residual_value_percentage(self, value):
        """Validate default residual value percentage."""
        if value is not None:
            if value < 0 or value > 100:
                raise serializers.ValidationError(
                    "Default residual value percentage must be between 0 and 100 percent."
                )
        return value
    
    def validate_default_useful_life_years(self, value):
        """Validate default useful life years."""
        if value is not None:
            if value <= 0:
                raise serializers.ValidationError(
                    "Default useful life years must be greater than 0."
                )
        return value
