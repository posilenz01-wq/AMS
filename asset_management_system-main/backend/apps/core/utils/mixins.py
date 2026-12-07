from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.validators import UniqueValidator
from django.db.models import Q, UniqueConstraint
import uuid
from apps.core.services.delete_service import DeleteService

class ReadOnlySerializerMixin:
    def update(self, instance, validated_data):
        raise serializers.ValidationError('This serializer is read-only')

    def create(self, validated_data):
        raise serializers.ValidationError('This serializer is read-only')

class DeleteModelMixin:
    """
    Mixin for soft deletion - sets is_deleted=True instead of actual deletion
    """
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        DeleteService.soft_delete(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
    

class BulkCreateModeMixin:
    """
    Mixin to enable bulk create mode for serializers.
    When bulk_mode is True in the context, the serializer will handle lists of objects for creation.
    """
    def setup_bulk_mode(self)->None:
        """
        Replace PrimaryKeyRelatedField with UUIDField for bulk operations.
        Stores original fields for later restoration.
        """
        self._original_fk_fields = {}
        self._modified_fk_fields = {}
        self._original_validators = {}

        for field_name, field in self.fields.items():
            # Handle the case where the field is a PrimaryKeyRelatedField
            if isinstance(field, serializers.PrimaryKeyRelatedField):
                # Store original field
                self._original_fk_fields[field_name] = field

                # Note: I need to pass the original field's required and allow_null attributes
                
                # Replace with UUIDField (no DB validation)
                self._modified_fk_fields[field_name] = serializers.UUIDField(
                    required=field.required,
                    allow_null=field.allow_null,
                    help_text=field.help_text,
                    label=field.label
                )

            # Handle the case where the field is a ManyToManyField with PrimaryKeyRelatedField
            elif isinstance(field, serializers.ManyRelatedField) and isinstance(field.child_relation, serializers.PrimaryKeyRelatedField):
                # Store original field
                self._original_fk_fields[field_name] = field

                # Replace with ListField of UUIDFields
                self._modified_fk_fields[field_name] = serializers.ListField(
                    child=serializers.UUIDField(),
                    required=field.required,
                    allow_null=field.allow_null,
                    help_text=field.help_text,
                    label=field.label
                )

            #  Extend as needed for other FK field types

            # -------------------------------
            # ✅ Remove UniqueValidator in bulk mode
            # -------------------------------
            if hasattr(field, "validators"):

                unique_validators = [
                    v for v in field.validators
                    if isinstance(v, UniqueValidator)
                ]

                if unique_validators:
                    # Save original validators
                    self._original_validators[field_name] = field.validators

                    # Remove only UniqueValidators
                    field.validators = [
                        v for v in field.validators
                        if not isinstance(v, UniqueValidator)
                    ]

        # Apply the new fields
        for field_name, new_field in self._modified_fk_fields.items():
            self.fields[field_name] = new_field

    # ---------------------------------------------------------
    # 2. Validate UniqueConstraints with minimal DB query
    # ---------------------------------------------------------
    def validate_unique_constraints_bulk(self, data_list):
        """
        Validate model UniqueConstraints in bulk.
        Queries only incoming combinations (not full table).
        """

        model = self.Meta.model
        constraints = self.get_unique_constraints()

        if not constraints:
            return

        errors = {}

        constraints_cache = self.context.get('bulk_constraint_cache')

        for constraint in constraints:
            cname = constraint.name
            fields = constraint.fields

            # -----------------------------
            # Build keys from payload
            # -----------------------------
            keys = []
            seen = set()
            payload_duplicates = []

            for item in data_list:
                key = tuple(item.get(f) for f in fields)

                # Skip incomplete keys
                if any(v in ("", None) for v in key):
                    continue

                if key in seen:
                    payload_duplicates.append(key)
                else:
                    seen.add(key)
                    keys.append(key)

            # -----------------------------
            # Payload duplicate error
            # -----------------------------
            if payload_duplicates:
                errors[cname] = {
                    "payload_duplicates": payload_duplicates
                }
                continue

            if not keys:
                continue

            
            const_cache = constraints_cache.get(cname, set())

            if const_cache:
                #  Use the caching available in context
                # Basically const_cache is a set()
                # sample {(True, "a", False), (False, "b",True)}
                # Use the cached data to check for conflicts
                conflicts = []
                for key in keys:
                    if key in const_cache:
                        conflicts.append(key)
                if conflicts:
                    errors[cname] = {
                        "already_exists": conflicts
                    }

            else:
                # -----------------------------
                # Minimal DB query for conflicts
                # -----------------------------
                q = Q()
                for key in keys:
                    lookup = dict(zip(fields, key))
                    q |= Q(**lookup)

                existing = set(
                    model.objects.filter(q)
                    .values_list(*fields)
                )

                if existing:
                    errors[cname] = {
                        "already_exists": list(existing)
                    }

        if errors:
            raise serializers.ValidationError(errors)

    def validate(self, attrs):
        """
        Convert UUIDs back to instances using cache.
        This way validated_data contains instances, just like normal mode!
        Then call the super().validate() to perform any additional validation that is implemented in the parent class.
        """
        fk_cache = self.context.get('bulk_fk_cache')
        
        if not fk_cache or not hasattr(self, '_modified_fk_fields'):    
            return super().validate(attrs)
        
        # Bulk mode - convert UUIDs to instances
        errors = {}
        
        # Only process the fields that were modified for the bulk mode
        for field_name, field in self._modified_fk_fields.items():
            if field_name not in attrs:
                continue

            field_value = attrs[field_name]
            if field_value is None:
                # None here is legitimate ONLY when the caller explicitly sent null
                # for a nullable FK field (e.g. to intentionally clear a relationship).
                # In the bulk UPDATE path, _strip_blank_fields() removes blank cells
                # before serializer validation, so None should never appear here for
                # omitted cells.  If None still reaches here it means
                # _convert_dropdown_values_to_ids produced it from an unresolvable
                # display name — that helper now preserves the original string instead
                # of writing None, so this branch is only hit by truly intentional
                # null values on allow_null=True FK fields.
                continue

            cache = fk_cache.get(field_name, {})
            
            # Handle single UUID (PrimaryKeyRelatedField)
            if isinstance(field_value, (str, uuid.UUID)) and field_value is not None:
                uuid_str = str(field_value)
                if not uuid_str:
                    errors[field_name] = f'{field_name} ID cannot be empty'
                elif uuid_str in cache:
                    attrs[field_name] = cache[uuid_str]
                else:
                    errors[field_name] = f'Invalid {field_name} ID: {uuid_str}'
            
            # Handle list of UUIDs (ManyToManyField)
            elif isinstance(field_value, list):
                instances = []
                for uuid_value in field_value:
                    uuid_str = str(uuid_value)
                    if not uuid_str:
                        errors[field_name] = f'{field_name} ID list contains empty ID'
                        break
                    elif uuid_str in cache:
                        instances.append(cache[uuid_str])
                    else:
                        errors[field_name] = f'Invalid {field_name} ID: {uuid_str}'
                        break
                
                if field_name not in errors:
                    attrs[field_name] = instances

        # Handle the uniqueness validation for fields that had UniqueValidator removed in bulk mode
        for field_name, original_validators in self._original_validators.items():
            if field_name not in attrs:
                continue
            
            field_value = attrs[field_name]
            if field_value is None:
                continue
            
            cache = fk_cache.get(field_name, {})

            for validator in original_validators:
                if isinstance(validator, UniqueValidator):
                    # Check if the value already exists in the cache (which represents existing DB values)
                    if isinstance(field_value, list):
                        for val in field_value:
                            if val in cache:
                                errors[field_name] = f'{field_name} value {val} must be unique'
                                break
                    else:
                        if field_value in cache:
                            errors[field_name] = f'{field_name} value {field_value} must be unique'
                            break
        
        if errors:
            raise serializers.ValidationError(errors)
        
        # Bulk mode: attrs can be dict or list
        data_list = attrs if isinstance(attrs, list) else [attrs]

        # Validate unique constraints in bulk
        self.validate_unique_constraints_bulk(data_list)
        
        return super().validate(attrs)
    
    def get_field_value_instance(self, field_name:str, key:str|uuid.UUID)->object|None:
        """
        Get the original field value instance before bulk mode modification.
        """

        fk_cache = self.context.get('bulk_fk_cache')

        if not fk_cache or not hasattr(self, '_modified_fk_fields'):    
            return None
        
        field_cache = fk_cache.get(field_name, {})
        return field_cache.get(str(key))
    
    def restore_original_fields(self):
        """
        Restore original fields after bulk operations are complete.
        This should be called after bulk creation is finished.
        """
        if hasattr(self, '_original_fk_fields'):
            for field_name, field in self._original_fk_fields.items():
                self.fields[field_name] = field
            delattr(self, '_original_fk_fields')
            delattr(self, '_modified_fk_fields')

        # Restore validators
        if hasattr(self, "_original_validators"):
            for field_name, validators in self._original_validators.items():
                self.fields[field_name].validators = validators

            delattr(self, "_original_validators")

    # ---------------------------------------------------------
    # 1. Extract UniqueConstraints from model
    # ---------------------------------------------------------
    def get_unique_constraints(self):
        model = self.Meta.model
        return [
            c for c in model._meta.constraints
            if isinstance(c, UniqueConstraint)
        ]