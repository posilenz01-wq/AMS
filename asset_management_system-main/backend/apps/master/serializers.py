"""
Serializers for the master app.
"""

import re
from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.assets.categories.models import AssetCategory
from apps.company.models import Company
from apps.master.models import (
    ActivityType,
    Location,
    Country, 
    State,
    Model, 
    Site,
    AssetStatus,
    AssetCondition,
    LocationType
    )
from apps.suppliers.models import Supplier
from apps.transactions.models import TransactionType

from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin
from apps.company.serializers import CompanyBasicInfoSerializer
from apps.users.serializers import UserDropDownSerializer
# import timezone
from django.utils import timezone
from apps.schedule.models import (
    UserGroup, UserGroupMember,
    CostTemplate, CostTemplateItem,
    ChecklistTemplate, ChecklistTemplateItem,
)

User = get_user_model()




class ManufacturerBasicSerializer(serializers.ModelSerializer):
    class Meta:
        from apps.assets.manufacturers.models import Manufacturer
        model = Manufacturer
        fields = ["id", "name"]


class ModelSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Model model.
    """

    manufacturer_name = serializers.CharField(
        source="manufacturer.name", read_only=True
    )
    manufacturer_detail = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Model
        fields = [
            "id",
            "name",
            "code",
            "manufacturer",
            "manufacturer_name",
            "manufacturer_detail",
            "description",
            "specifications",
            "is_deleted",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
        ]

    def get_manufacturer_detail(self, obj):
        if obj.manufacturer:
            return {"id": str(obj.manufacturer.id), "name": obj.manufacturer.name}
        return None
        read_only_fields = ["id", "created_at", "created_by", "created_by_detail", "updated_at", "updated_by", "updated_by_detail"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def validate(self, data):
        """
        Validate name uniqueness (per manufacturer), so a duplicate reports a
        field-level error instead of hitting the DB's UniqueConstraint and
        surfacing as a generic, un-field-mapped IntegrityError.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        instance = getattr(self, "instance", None)
        name = data.get("name")
        manufacturer = data.get("manufacturer") or (instance.manufacturer if instance else None)

        if name and manufacturer:
            existing = Model.objects.filter(
                name__iexact=name, manufacturer=manufacturer
            ).exclude(id=instance.id if instance else None).first()

            if existing:
                raise serializers.ValidationError({
                    "name": f"A model with name '{name}' already exists for this manufacturer."
                })

        return data

    def create(self, validated_data):
        """
        Create and return a new Model instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create model instance
        model = Model.objects.create(**validated_data)

        return model

    def update(self, instance, validated_data):
        """
        Update and return an existing Model instance, given the validated data.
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

class ModelMobileListSerializer(ModelSerializer):

    class Meta(ModelSerializer.Meta):
        fields = [
            'id',
            'name',
            "code",
            "manufacturer",
            "manufacturer_name",
        ] 

class ModelMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """
    class Meta:
        model = Model
        fields = ["id", "name"]


class ModelWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """
    class Meta:
        model = Model
        fields = ["id", "name", "manufacturer_id"]

class CountrySerializer(serializers.ModelSerializer):
    """
    Serializer for the Country model.
    """

    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Country
        fields = [
            "id",
            "name",
            "code",
            "is_active",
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
        ]


class StateSerializer(serializers.ModelSerializer):
    """
    Serializer for the State model.
    """

    country_detail = CountrySerializer(source="country", read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = State
        fields = [
            "id",
            "name",
            "code",
            "country",
            "country_detail",
            "is_active",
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
        ]


class SiteSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Site model.
    """

    state_detail = StateSerializer(source="state", read_only=True)
    country_detail = CountrySerializer(source="country", read_only=True)
    location_count = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Site
        fields = [
            "id",
            "name",
            "company",
            "address_line1",
            "address_line2",
            "city",
            "zip_code",
            "state",
            "state_detail",
            "country",
            "country_detail",
            "is_deleted",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
            "location_count",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
            "location_count",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_location_count(self, obj):
        """
        Get the count of locations at this site.
        """
        if hasattr(obj, "location_count"):
            return obj.location_count
        
        # Fallback to counting related locations if not annotated
        return obj.locations.count()

    def validate_zip_code(self, value):
        """
        Validate the zip code format (Only allows alphanumeric and spaces, and must be between 3 and 10 characters).
        """
        if not value:
            return None  # Allow blank zip code
        
        if not re.match(r'^[A-Za-z0-9 ]{3,10}$', value):
            raise serializers.ValidationError(
                "Zip code must be 3-10 characters long and can only contain letters, numbers, and spaces."
            )
        
        return value

    def validate(self, data):
        """
        Validate the site data.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        # Validate state belongs to country
        state = data.get("state")
        country = data.get("country")

        if state and country and state.country_id != country.id:
            raise serializers.ValidationError({
                'state': f'The selected state "{state.name}" does not belong to the selected country "{country.name}".'
            })

        # Name uniqueness (scoped the same way as the model's own
        # UniqueConstraint on (name, company)), so a duplicate reports a
        # field-level error instead of hitting the DB constraint and
        # surfacing as a generic, un-field-mapped IntegrityError.
        instance = getattr(self, "instance", None)
        name = data.get("name")
        company = data.get("company") if "company" in data else (instance.company if instance else None)

        if name:
            existing = Site.objects.filter(
                name__iexact=name, company=company
            ).exclude(id=instance.id if instance else None).first()

            if existing:
                raise serializers.ValidationError({
                    "name": f"A site with name '{name}' already exists."
                })

        return data

    def create(self, validated_data):
        """
        Create and return a new Site instance, given the validated data.
        """
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        return super().create(validated_data)

    def update(self, instance, validated_data):
        """
        Update and return an existing Site instance, given the validated data.
        """
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance

class SiteMobileListSerializer(SiteSerializer):

    class Meta(SiteSerializer.Meta):
        fields = [
            'id',
            'name',
            'company',
            'city',
            'state_detail'
        ]

class SiteMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """
    class Meta:
        model = Site
        fields = ["id", "name"]


class SiteWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """
    class Meta:
        model = Site
        fields = ["id", "name"]

class LocationSerializer(BulkCreateModeMixin, CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the Location model.
    """

    site_detail = SiteSerializer(source="site", read_only=True)
    parent_location_detail = serializers.SerializerMethodField()
    child_count = serializers.SerializerMethodField()
    asset_count = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Location
        fields = [
            "id",
            "name",
            "site",
            "site_detail",
            "location_type",
            "description",
            "parent_location",
            "parent_location_detail",
            "location_hierarchy",
            "address",
            "latitude",
            "longitude",
            "is_deleted",
            "created_at",
            "created_by",
            "created_by_detail",
            "updated_at",
            "updated_by",
            "updated_by_detail",
            "child_count",
            "asset_count",
            "tree_id",
            "lft",
            "rght",
            "level",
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
            "location_hierarchy",
            "address",
            'tree_id',
            'lft',
            'rght',
            'level',
        ]
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_parent_location_detail(self, obj):
        """
        Get the parent location details.
        """
        if obj.parent_location:
            return {
                "id": str(obj.parent_location.id),
                "name": obj.parent_location.name,
                "location_type": obj.parent_location.location_type,
                # Read by the "Parent Location" table column (parent_location_detail.location_hierarchy)
                "location_hierarchy": obj.parent_location.location_hierarchy,
            }
        return None

    def get_child_count(self, obj):
        """
        Get the count of child locations.
        """
        # Use annotated field if available, otherwise fallback to counting
        if hasattr(obj, 'child_count'):
            return obj.child_count
        return obj.child_locations.filter(is_deleted=False).count()

    def get_asset_count(self, obj):
        """
        Get the count of assets at this location.
        """
        # Use annotated field if available, otherwise fallback to counting
        if hasattr(obj, 'asset_count'):
            return obj.asset_count
        return obj.assets.count()

    def validate_location_type(self, value):
        """
        Ensure location_type is not null or empty.
        """
        if not value or not str(value).strip():
            raise serializers.ValidationError("Location type is required.")
        return value

    def validate_latitude(self, value):
        """
        Validate latitude value is between -90 and 90.
        """

        if isinstance(value, str):
            value = float(value)

        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError("Latitude must be between -180 and 180.")
        return value

    def validate_longitude(self, value):
        """
        Validate longitude value is between -180 and 180.
        """
        if isinstance(value, str):
            value = float(value)

        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value

    def validate(self, data):
        """
        Validate the location data.
        """
        # Sentinel to detect missing keys in PATCH (distinct from explicitly setting None)
        _UNSET = object()


        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        instance = getattr(self, "instance", None)

        # Bulk mode: populate site from the parent_location instance when not explicitly provided
        if self.context.get("bulk_mode") and data.get("parent_location") and not data.get("site"):
            data["site"] = data["parent_location"].site

        # Resolve effective values (handles both POST and PATCH)
        site = data.get("site") or (instance.site if instance else None)
        location_type = data.get("location_type") or (instance.location_type if instance else None)
        parent_location = data.get("parent_location", _UNSET)
        if parent_location is _UNSET:
            parent_location = instance.parent_location if instance else None
        name = data.get("name")

        # -----------------------------------------------------------------------
        # 1️⃣ Name uniqueness (company-wide, case-insensitive)
        # -----------------------------------------------------------------------
        if name:
            if site is not None:
                existing_location = Location.objects.filter(
                    name__iexact=name,
                    site=site,
                    parent_location=parent_location,
                ).exclude(id=instance.id if instance else None).first()

                if existing_location:
                    raise serializers.ValidationError({
                        "name": (
                            f"A location with name '{name}' already exists "
                            f"under the same site and parent location."
                        )
                    })

        # -----------------------------------------------------------------------
        # 2️⃣ Parent integrity checks
        # -----------------------------------------------------------------------
        if parent_location is not None:

            # Cannot be its own parent
            if instance and instance.id == parent_location.id:
                raise serializers.ValidationError(
                    "Location cannot be its own parent."
                )

            # Parent must belong to the same site
            if site and parent_location.site_id != site.id:
                raise serializers.ValidationError(
                    "Parent location must be in the same site."
                )
            elif instance and not site and parent_location.site_id != instance.site_id:
                raise serializers.ValidationError(
                    "Parent location must be in the same site."
                )

            # Parent must not be soft-deleted
            if parent_location.is_deleted:
                raise serializers.ValidationError({
                    "parent_location": (
                        f"Parent location '{parent_location.name}' has been deleted "
                        f"and cannot be used as a parent."
                    )
                })

            # Parent must not be a descendant of the current instance (circular ref)
            if instance:
                child_locations = self._get_all_child_locations(instance)
                if parent_location.id in [child.id for child in child_locations]:
                    raise serializers.ValidationError(
                        "Circular reference detected in location hierarchy."
                    )

        # -----------------------------------------------------------------------
        # 3️⃣ First location for a site must be BUILDING
        # -----------------------------------------------------------------------
        if instance is None and site:
            existing_types = set(
                Location.objects.filter(
                    site=site,
                    is_deleted=False
                ).values_list("location_type", flat=True)
            )
            if not existing_types and location_type != LocationType.BUILDING:
                raise serializers.ValidationError({
                    "location_type": "The first location for a site must be a Building."
                })

        # -----------------------------------------------------------------------
        # 4️⃣ BUILDING cannot have a parent; non-BUILDING must have a parent
        # -----------------------------------------------------------------------
        if location_type == LocationType.BUILDING:
            if parent_location is not None:
                raise serializers.ValidationError({
                    "parent_location": "Building cannot have a parent location."
                })
        else:
            if parent_location is None:
                allowed_parents = LocationType.get_ascendents(location_type)
                allowed_labels = ", ".join(LocationType(t).label for t in allowed_parents)
                raise serializers.ValidationError({
                    "parent_location": (
                        f"{LocationType(location_type).label} must have a parent. "
                        f"Allowed parent types: {allowed_labels}."
                    )
                })

            # -----------------------------------------------------------------------
            # 5️⃣ Immediate parent type must be allowed
            # -----------------------------------------------------------------------
            allowed_parents = LocationType.get_ascendents(location_type)
            if parent_location.location_type not in allowed_parents:
                allowed_labels = ", ".join(LocationType(t).label for t in allowed_parents)
                raise serializers.ValidationError({
                    "parent_location": (
                        f"{LocationType(location_type).label} cannot have a parent of type "
                        f"{LocationType(parent_location.location_type).label}. "
                        f"Allowed parent types: {allowed_labels}."
                    )
                })

            # -----------------------------------------------------------------------
            # 6️⃣ Full ancestor chain — each consecutive pair must be valid
            #    Also checks for soft-deleted / inactive nodes mid-chain
            # -----------------------------------------------------------------------
            child_type = location_type
            ancestor = parent_location
            while ancestor is not None:
                # Soft-deleted node in the middle of a live chain
                if ancestor.is_deleted:
                    raise serializers.ValidationError({
                        "parent_location": (
                            f"Ancestor '{ancestor.name}' in the hierarchy has been deleted. "
                            f"The location chain is broken."
                        )
                    })

                allowed_for_child = LocationType.get_ascendents(child_type)
                if ancestor.location_type not in allowed_for_child:
                    raise serializers.ValidationError({
                        "parent_location": (
                            f"Invalid hierarchy: {LocationType(ancestor.location_type).label} "
                            f"cannot be an ancestor of {LocationType(child_type).label}."
                        )
                    })

                child_type = ancestor.location_type
                ancestor = getattr(ancestor, "parent_location", None)

        # -----------------------------------------------------------------------
        # 7️⃣ On location_type change — validate against existing parent (PATCH)
        # -----------------------------------------------------------------------
        if instance and "location_type" in data:
            new_type = data["location_type"]
            effective_parent = data.get("parent_location", instance.parent_location)

            if new_type != LocationType.BUILDING and effective_parent is not None:
                allowed_parents = LocationType.get_ascendents(new_type)
                if effective_parent.location_type not in allowed_parents:
                    allowed_labels = ", ".join(LocationType(t).label for t in allowed_parents)
                    raise serializers.ValidationError({
                        "location_type": (
                            f"Cannot change type to {LocationType(new_type).label}. "
                            f"Existing parent is of type "
                            f"{LocationType(effective_parent.location_type).label}. "
                            f"Allowed parent types: {allowed_labels}."
                        )
                    })

            # -----------------------------------------------------------------------
            # 8️⃣ On location_type change — validate all descendants are still valid
            # -----------------------------------------------------------------------
            self._validate_descendants_on_type_change(instance, new_type)

        # -----------------------------------------------------------------------
        # 9️⃣ On parent change — validate existing children are still valid
        # -----------------------------------------------------------------------
        if instance and "parent_location" in data:
            self._validate_children_on_parent_change(instance, location_type)

        return data


    # ---------------------------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------------------------

    def _validate_descendants_on_type_change(self, instance, new_type):
        """
        Recursively validate that all descendants remain valid
        if the instance's location_type changes to new_type.
        """
        for child in instance.child_locations.filter(is_deleted=False):
            allowed = LocationType.get_ascendents(child.location_type)
            if new_type not in allowed:
                raise serializers.ValidationError({
                    "location_type": (
                        f"Changing type to {LocationType(new_type).label} "
                        f"breaks child '{child.name}' of type "
                        f"{LocationType(child.location_type).label}."
                    )
                })
            # Recurse — grandchildren and beyond
            self._validate_descendants_on_type_change(child, child.location_type)


    def _validate_children_on_parent_change(self, instance, new_type):
        """
        When a location is moved to a new parent, its children's types
        must still be valid under the current (possibly unchanged) type.
        This re-validates the subtree rooted at instance.
        """
        for child in instance.child_locations.filter(is_deleted=False):
            allowed = LocationType.get_ascendents(child.location_type)
            if new_type not in allowed:
                raise serializers.ValidationError({
                    "parent_location": (
                        f"Moving this location breaks child '{child.name}' of type "
                        f"{LocationType(child.location_type).label}. "
                        f"{LocationType(new_type).label} is not an allowed parent "
                        f"for {LocationType(child.location_type).label}."
                    )
                })
            self._validate_children_on_parent_change(child, child.location_type)

    def _get_all_child_locations(self, location):
        """
        Recursively get all child locations.
        """
        result = []
        children = location.child_locations.all()

        for child in children:
            result.append(child)
            result.extend(self._get_all_child_locations(child))

        return result

    def create(self, validated_data):
        """
        Create and return a new Location instance, given the validated data.
        """
        request = self.context.get("request")
        user = self.context.get("user") or (request.user if request else None)

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        validated_data["created_at"] = timezone.now()

        # Create the location instance
        location = super().create(validated_data)

        return location

    def update(self, instance, validated_data):
        """
        Update and return an existing Location instance, given the validated data.
        """
        request = self.context.get("request")
        user = self.context.get("user") or (request.user if request else None)

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        validated_data["updated_at"] = timezone.now()

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance


class LocationMobileDetailSerializer(CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    site_detail = serializers.SerializerMethodField()
    parent_location_detail = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = [
            'id',
            'name',
            'site_detail',
            'location_type',
            'location_hierarchy',
            'parent_location_detail',
            'latitude',
            'longitude',
            'description',
        ]

    def get_site_detail(self, obj):
        if obj.site:
            return {
                "id": str(obj.site.id),
                "name": obj.site.name,
            }
        return None

    def get_parent_location_detail(self, obj):
        if obj.parent_location:
            return {
                "id": str(obj.parent_location.id),
                "name": obj.parent_location.name,
                "location_type": obj.parent_location.location_type,
            }
        return None


class LocationMobileListSerializer(LocationSerializer):
    site_detail = serializers.SerializerMethodField()
    parent_location_detail = serializers.SerializerMethodField()
    
    class Meta(LocationSerializer.Meta):
        fields = [
            'id',
            'name',
            'site_detail',
            'parent_location_detail',
            'location_hierarchy',
            'location_type',
            'description',
            'latitude',
            'longitude',
        ]
    
    def get_site_detail(self, obj):
        if obj.site:
            return {
                "id": str(obj.site.id),
                "name": obj.site.name,
            }
        return None
    
    def get_parent_location_detail(self, obj):
        if obj.parent_location:
            return {
                "id": str(obj.parent_location.id),
                "name": obj.parent_location.name,
                "location_type": obj.parent_location.location_type,
            }
        return None
    
class LocationMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """
    parent_location_detail = serializers.SerializerMethodField()
    has_child = serializers.SerializerMethodField()
    class Meta:
        model = Location
        fields = ["id", "name", "parent_location", "parent_location_detail", "site", "has_child"]
    
    def get_parent_location_detail(self, obj):
        """
        Get the parent location details.
        """
        if obj.parent_location:
            return {
                "id": str(obj.parent_location.id),
                "name": obj.parent_location.name,
                "location_type": obj.parent_location.location_type,
            }
        return None

    def get_has_child(self, obj):
        """
        Uses annotated field → No DB hit (Avoids N+1).
        """
        return getattr(obj, "child_count", 0) > 0


class LocationWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """

    parent_location_detail = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = [
            "id", 
            "name",
            "location_type",
            "parent_location", 
            "parent_location_detail",
            "site"
            ]


    def get_parent_location_detail(self, obj):
        """
        Get the parent location details.
        """
        if obj.parent_location:
            return {
                "id": str(obj.parent_location.id),
                "name": obj.parent_location.name,
                "location_type": obj.parent_location.location_type,
            }
        return None



class AssetStatusSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetStatus model.
    """

    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = AssetStatus
        fields = "__all__"
        read_only_fields = ["id", "created_at", "created_by", "created_by_detail", "updated_at", "updated_by", "updated_by_detail"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def validate(self, data):
        """
        Validate the asset status data.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        instance = getattr(self, "instance", None)
        company = data.get("company")

        if instance and not company:
            company = instance.company

        # Check if name is unique within the company
        if "name" in data:
            name = data["name"]
            query = AssetStatus.objects.filter(company=company, name__iexact=name)
            if instance:
                query = query.exclude(id=instance.id)
            if query.exists():
                raise serializers.ValidationError({
                    "name": f"Asset Status with name '{name}' already exists in this company"
                })

        return data

    def create(self, validated_data):

        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        validated_data['created_at'] = timezone.now()

        # Create asset_status instance
        asset_status = AssetStatus.objects.create(**validated_data)

        return asset_status

    def update(self, instance, validated_data):

        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        validated_data['updated_at'] = timezone.now()

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance
    
class AssetStatusMobileListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetStatus
        fields = ["id", "name", "description", "include_in_utilization"]

class AssetStatusMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetStatus
        fields = ["id", "name"]

class AssetStatusWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetStatus
        fields = ["id", "name"]

class AssetConditionSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the AssetCondition model.
    """

    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = AssetCondition
        fields = "__all__"
        read_only_fields = ["id", "created_at", "created_by", "created_by_detail", "updated_at", "updated_by", "updated_by_detail"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def validate(self, data):
        """
        Validate name uniqueness (per company), so a duplicate reports a
        field-level error instead of hitting the DB's UniqueConstraint and
        surfacing as a generic, un-field-mapped IntegrityError.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            data = super().validate(data)

        instance = getattr(self, "instance", None)
        name = data.get("name")
        company = data.get("company") or (instance.company if instance else None)

        if name and company:
            existing = AssetCondition.objects.filter(
                name__iexact=name, company=company
            ).exclude(id=instance.id if instance else None).first()

            if existing:
                raise serializers.ValidationError({
                    "name": f"An asset condition with name '{name}' already exists."
                })

        return data

    def create(self, validated_data):

        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        validated_data['created_at'] = timezone.now()

        # Create asset_condition instance
        asset_condition = AssetCondition.objects.create(**validated_data)

        return asset_condition

    def update(self, instance, validated_data):

        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        validated_data['updated_at'] = timezone.now()

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance
    
class AssetConditionMobileListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetCondition
        fields = ["id", "name", "description"]
        
class AssetConditionMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetCondition
        fields = ["id", "name"]


class AssetConditionWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for Web: returns only id, name (list from root -> current).
    """

    class Meta:
        model = AssetCondition
        fields = ["id", "name"]


class ActivityTypeSerializer(serializers.ModelSerializer):
    """
    Serializer for the ActivityType model.
    """

    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = ActivityType
        fields = [
            "id",
            "name",
            "description",
            "company",
            "payment_required",
            "checklist_required",
            "file_upload_required",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by", "updated_by"]
        ref_name = 'MasterActivityType'


    def validate_name(self, value):
        """
        Validate the name field.
        """
        if not value:
            raise serializers.ValidationError("Name is required")

        return value

    def validate(self, data):
        """
        Validate the activity type data.
        """
        # Check for duplicate name within the company
        company = data.get("company")
        name = data.get("name")
        
        if company and name:
            query = ActivityType.objects.filter(company=company, name__iexact=name)
            
            if self.instance:
                query = query.exclude(id=self.instance.id)
            
            if query.exists():
                raise serializers.ValidationError(
                    {"name": f"Activity type with name '{name}' already exists in this company"}
                )
        
        return data

    def create(self, validated_data):
        """
        Create and return a new ActivityType instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user
        
        # Only set created_by if user is authenticated
        if not validated_data.get("created_by") and user:
            validated_data["created_by"] = user

        if not validated_data.get("updated_by") and user:
            validated_data["updated_by"] = user 
        
        # Create activity type instance
        activity_type = ActivityType.objects.create(**validated_data)
        
        return activity_type

    def update(self, instance, validated_data):
        """
        Update and return an existing ActivityType instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user
        
        # Only set updated_by if user is authenticated
        if not validated_data.get("updated_by") and user:
            validated_data["updated_by"] = user
        
        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        return instance
    

class ActivityTypeMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for the ActivityType model.
    """

    class Meta:
        model = ActivityType
        fields = [
            "id",
            "name",
        ]


class ActivityTypeWebDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for the ActivityType model.
    """

    class Meta:
        model = ActivityType
        fields = [
            "id",
            "name",
        ]


class UserGroupSerializer(serializers.ModelSerializer):
    """
    Serializer for UserGroup model.
    """
    users_count = serializers.SerializerMethodField()
    users_detail = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)
    user_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = UserGroup
        # is_active is deprecated for schedule masters (superseded by is_deleted) - excluded
        # from the API rather than dropped from the DB to avoid an out-of-band migration.
        exclude = ['is_active']
        read_only_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by', 'users_count', 'users_detail')

    def get_users_count(self, obj):
        """
        Get the count of users in this user group.
        """
        return obj.members.count()

    def get_users_detail(self, obj):
        """
        Get the details of users in this user group.
        """
        return [
            {
                "id": str(member.user.id),
                "name": f"{member.user.first_name} {member.user.last_name}".strip(),
                "email": member.user.email,
            }
            for member in obj.members.select_related('user')
        ]

    def validate_user_ids(self, user_ids):
        from apps.core.validators import validate_assignable_users
        return validate_assignable_users(
            user_ids,
            require_active=True,
            require_app_access=True,
            label="users",
        )

    def create(self, validated_data):
        """
        Create and return a new UserGroup instance, given the validated data.
        """
        # Extract user_ids from validated_data
        user_ids = validated_data.pop('user_ids', [])

        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create user group instance
        user_group = UserGroup.objects.create(**validated_data)

        # Create UserGroupMember instances for each user_id
        for user_id in user_ids:
            UserGroupMember.objects.get_or_create(
                user_group=user_group,
                user_id=user_id
            )

        return user_group
    
    def update(self, instance, validated_data):
        """
        Update and return an existing UserGroup instance, given the validated data.
        """
        # Extract user_ids from validated_data
        user_ids = validated_data.pop('user_ids', None)

        # Get the current user from the context
        user = self.context["request"].user

        # Only set updated_by if user is authenticated
        if not validated_data.get("updated_by") and user:
            validated_data["updated_by"] = user

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update UserGroupMembers if user_ids provided
        if user_ids is not None:
            # Remove existing members
            instance.members.all().delete()

            # Create new members
            for user_id in user_ids:
                UserGroupMember.objects.get_or_create(
                    user_group=instance,
                    user_id=user_id
                )

        return instance
    
class UserGroupMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for UserGroup model.
    """

    class Meta:
        model = UserGroup
        fields = ['id', 'name']

class UserGroupWebDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for UserGroup model.
    """

    class Meta:
        model = UserGroup
        fields = ['id', 'name']

class UserGroupMemberSerializer(serializers.ModelSerializer):
    """
    Serializer for UserGroupMember model.
    """
    class Meta:
        model = UserGroupMember
        fields = '__all__'
        read_only_fields = ('id', 'created_at')


class CostTemplateItemSerializer(serializers.ModelSerializer):
    """
    Serializer for CostTemplateItem model.
    """
    class Meta:
        model = CostTemplateItem
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class CostTemplateSerializer(serializers.ModelSerializer):
    """
    Serializer for CostTemplate model.
    """
    items = CostTemplateItemSerializer(many=True, read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = CostTemplate
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')


class CostTemplateMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for CostTemplate model.
    """

    class Meta:
        model = CostTemplate
        fields = ['id', 'name']


class CostTemplateWebDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for CostTemplate model.
    """

    class Meta:
        model = CostTemplate
        fields = ['id', 'name']


class ChecklistTemplateItemSerializer(serializers.ModelSerializer):
    """
    Serializer for ChecklistTemplateItem model.
    """
    class Meta:
        model = ChecklistTemplateItem
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class ChecklistTemplateSerializer(serializers.ModelSerializer):
    """
    Serializer for ChecklistTemplate model.
    """
    items = ChecklistTemplateItemSerializer(many=True, read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)
    
    # Add a write-only field for items
    items_data = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = ChecklistTemplate
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')
    
    def create(self, validated_data):
        """
        Create a checklist template with its items.
        """
        # Extract items data
        items_data = validated_data.pop('items_data', [])

        user = self.context["request"].user

        if not validated_data.get("created_by") and user:
            validated_data["created_by"] = user

        if not validated_data.get("updated_by") and user:
            validated_data["updated_by"] = user
        
        # Create the checklist template
        checklist_template = ChecklistTemplate.objects.create(**validated_data)
        
        # Create the checklist template items
        for item_data in items_data:
            ChecklistTemplateItem.objects.create(
                checklist_template=checklist_template,
                question=item_data.get('question', ''),
                display_order=item_data.get('display_order', 0)
            )
        
        return checklist_template
    
    def update(self, instance, validated_data):
        """
        Update a checklist template with its items.
        """
        # Extract items data
        items_data = validated_data.pop('items_data', [])

        user = self.context["request"].user

        if not validated_data.get("updated_by") and user:
            validated_data["updated_by"] = user
        
        # Update the checklist template
        instance = super().update(instance, validated_data)
        
        # Delete existing items if new items are provided
        if items_data:
            instance.items.all().delete()
            
            # Create new items
            for item_data in items_data:
                ChecklistTemplateItem.objects.create(
                    checklist_template=instance,
                    question=item_data.get('question', ''),
                    display_order=item_data.get('display_order', 0)
                )
        
        return instance
    

class ChecklistTemplateMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for ChecklistTemplate model.
    """

    class Meta:
        model = ChecklistTemplate
        fields = ['id', 'name']

    
class ChecklistTemplateWebDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for ChecklistTemplate model.
    """

    class Meta:
        model = ChecklistTemplate
        fields = ['id', 'name']
