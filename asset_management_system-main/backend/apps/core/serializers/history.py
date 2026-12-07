from rest_framework import serializers


class ModelHistorySerializer(serializers.Serializer):
    """
    Common serializer for model history records with field change detection.
    """
    id = serializers.CharField()
    history_id = serializers.CharField()
    history_date = serializers.DateTimeField()
    history_type = serializers.CharField()
    changed_by = serializers.SerializerMethodField()
    change_reason = serializers.CharField(source='history_change_reason', allow_null=True)
    field_changes = serializers.SerializerMethodField()

    def __init__(self, *args, **kwargs):
        self.model_serializer_class = kwargs.pop('model_serializer_class', None)
        super().__init__(*args, **kwargs)

    def get_changed_by(self, obj):
        if obj.history_user:
            return {
                'id': str(obj.history_user.id),
                'username': obj.history_user.username,
                'name': f"{obj.history_user.first_name} {obj.history_user.last_name}".strip()
            }
        return None

    def get_field_changes(self, obj):
        """
        Compare current record with previous record to detect field changes.
        """
        if not self.model_serializer_class or obj.history_type == '+':
            return []

        # Get previous record
        previous_record = obj.prev_record
        if not previous_record:
            return []

        changes = []

        # Get field names from the model serializer
        serializer_fields = self.model_serializer_class().get_fields()

        for field_name, field in serializer_fields.items():
            # Skip read-only fields and computed fields
            if field.read_only or isinstance(field, serializers.SerializerMethodField):
                continue

            # Get current and previous values
            current_value = getattr(obj, field_name, None)
            previous_value = getattr(previous_record, field_name, None)

            # Skip if values are the same
            if current_value == previous_value:
                continue

            # Format values for display
            current_display = self._format_field_value(field_name, current_value, field)
            previous_display = self._format_field_value(field_name, previous_value, field)

            changes.append({
                'field_name': field_name,
                'field_label': getattr(field, 'label', field_name.replace('_', ' ').title()),
                'old_value': previous_display,
                'new_value': current_display
            })

        return changes

    def _format_field_value(self, field_name, value, field):
        """
        Format field value for display based on field type.
        """
        if value is None:
            return None

        # Handle foreign key fields
        if hasattr(field, 'queryset'):
            if hasattr(value, 'name'):
                return str(value.name)
            elif hasattr(value, '__str__'):
                return str(value)
            return str(value)

        # Handle choice fields
        if hasattr(field, 'choices') and field.choices:
            choice_dict = dict(field.choices)
            return choice_dict.get(value, str(value))

        # Handle boolean fields
        if isinstance(field, serializers.BooleanField):
            return 'Yes' if value else 'No'

        return str(value)