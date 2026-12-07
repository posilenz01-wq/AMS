"""
Serializers for table_config app.

UserTablePreferenceSerializer
    Used for GET/PATCH on the preference endpoint.  Validates that the
    ``preferences`` JSONField contains only permitted override keys
    (visible, order, width) and correct value types.

SingleFieldOperationSerializer
    Validates the ``{"value": <typed>}`` body for single-field operation PATCH.
    Pass ``operation`` in serializer context for type enforcement.
"""
from rest_framework import serializers

from apps.table_config.models import UserTablePreference

_ALLOWED_OVERRIDE_KEYS = frozenset({"visible", "order", "width"})

# Maps operation name → expected Python type (used by SingleFieldOperationSerializer)
_OPERATION_VALUE_TYPE: dict[str, type] = {
    "visibility": bool,
    "width": int,
    "order": int,
}


class UserTablePreferenceSerializer(serializers.ModelSerializer):
    """
    Serializer for ``UserTablePreference``.

    Used for both reading (GET preferences) and updating (PATCH preferences).
    The ``id``, ``table_name``, ``created_at``, and ``updated_at`` fields are
    read-only; only ``preferences`` may be supplied in a PATCH body.
    """

    class Meta:
        model = UserTablePreference
        fields = ["id", "table_name", "platform", "view_name", "preferences", "created_at", "updated_at"]
        read_only_fields = ["id", "table_name", "platform", "view_name", "created_at", "updated_at"]

    def validate_preferences(self, value):
        """
        Validate the ``preferences`` JSON payload.

        Rules enforced:
        - Must be a plain dict (not a list or scalar).
        - Each column entry must itself be a dict.
        - Only ``visible``, ``order``, and ``width`` override keys are allowed.
        - ``visible`` must be a boolean; ``order`` and ``width`` must be integers.
        """
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "preferences must be a JSON object (dict)."
            )

        for col_key, overrides in value.items():
            if not isinstance(overrides, dict):
                raise serializers.ValidationError(
                    f"preferences['{col_key}'] must be a JSON object."
                )

            unknown = set(overrides.keys()) - _ALLOWED_OVERRIDE_KEYS
            if unknown:
                raise serializers.ValidationError(
                    f"preferences['{col_key}'] contains unknown keys: {sorted(unknown)}. "
                    f"Allowed keys: {sorted(_ALLOWED_OVERRIDE_KEYS)}."
                )

            if "visible" in overrides and not isinstance(overrides["visible"], bool):
                raise serializers.ValidationError(
                    f"preferences['{col_key}']['visible'] must be a boolean."
                )

            if "order" in overrides and not isinstance(overrides["order"], int):
                raise serializers.ValidationError(
                    f"preferences['{col_key}']['order'] must be an integer."
                )

            if "width" in overrides and not isinstance(overrides["width"], int):
                raise serializers.ValidationError(
                    f"preferences['{col_key}']['width'] must be an integer."
                )

        return value


class SingleFieldOperationSerializer(serializers.Serializer):
    """
    Validates the ``{"value": <typed>}`` body for a single-field operation PATCH.

    Pass ``operation`` in serializer context for runtime type enforcement:

        SingleFieldOperationSerializer(data=request.data, context={"operation": "visibility"})

    Without context the ``value`` field accepts any JSON-serializable type (type
    checking is then delegated to the service layer).
    """

    value = serializers.JSONField()

    def validate_value(self, value):
        operation = self.context.get("operation")
        expected = _OPERATION_VALUE_TYPE.get(operation)

        if expected is bool:
            if not isinstance(value, bool):
                raise serializers.ValidationError(
                    "Expected a boolean (true/false) for 'visibility'."
                )
        elif expected is int:
            # bool is a subclass of int — reject it explicitly
            if not isinstance(value, int) or isinstance(value, bool):
                raise serializers.ValidationError(
                    f"Expected an integer for '{operation}'."
                )

        return value
