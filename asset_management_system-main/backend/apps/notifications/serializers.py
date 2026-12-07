from rest_framework import serializers
from apps.notifications.models import (
    Notification, NotificationStatus,
    NotificationPreference, NotificationChannel, NotificationFrequency,
)


class NotificationListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing notifications.
    """
    user = serializers.CharField(source='user.id')
    created_at = serializers.DateTimeField(source='created_date')
    read = serializers.SerializerMethodField()
    related_entity_type = serializers.SerializerMethodField()
    related_entity_id = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'title', 'message', 'notification_type',
            'created_at', 'read', 'related_entity_type', 'related_entity_id', 'metadata'
        ]

    def get_read(self, obj):
        return obj.status == NotificationStatus.READ

    def get_related_entity_type(self, obj):
        return obj.metadata.get('related_entity_type') if obj.metadata else None

    def get_related_entity_id(self, obj):
        return obj.metadata.get('related_entity_id') if obj.metadata else None


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.id', read_only=True)
    channels = serializers.SerializerMethodField()

    class Meta:
        model = NotificationPreference
        fields = ['id', 'user', 'notification_type', 'channels', 'frequency', 'enabled']
        read_only_fields = ['id', 'user', 'notification_type']

    def get_channels(self, obj):
        return {
            'in_app': NotificationChannel.IN_APP in (obj.channels or []),
            'email':  NotificationChannel.EMAIL  in (obj.channels or []),
            'sms':    NotificationChannel.SMS    in (obj.channels or []),
            'push':   NotificationChannel.PUSH   in (obj.channels or []),
        }


class NotificationPreferenceUpdateSerializer(serializers.ModelSerializer):
    channels = serializers.DictField(child=serializers.BooleanField(), required=False)
    frequency = serializers.ChoiceField(choices=NotificationFrequency.choices, required=False)
    enabled = serializers.BooleanField(required=False)

    class Meta:
        model = NotificationPreference
        fields = ['channels', 'frequency', 'enabled']

    def validate_channels(self, value):
        unknown = set(value.keys()) - {'in_app', 'email', 'sms', 'push'}
        if unknown:
            raise serializers.ValidationError(f"Unknown channel keys: {unknown}")
        return value

    def to_representation(self, instance):
        return NotificationPreferenceSerializer(instance, context=self.context).data

    def update(self, instance, validated_data):
        if 'channels' in validated_data:
            d = validated_data['channels']  # dict at this point — safe for DRF internals
            validated_data['channels'] = [
                ch for flag, ch in [
                    (d.get('in_app'), NotificationChannel.IN_APP),
                    (d.get('email'),  NotificationChannel.EMAIL),
                    (d.get('sms'),    NotificationChannel.SMS),
                    (d.get('push'),   NotificationChannel.PUSH),
                ] if flag
            ]
        return super().update(instance, validated_data)


class NotificationChannelSerializer(serializers.Serializer):
    in_app = serializers.BooleanField(required=False)
    email  = serializers.BooleanField(required=False)
    sms    = serializers.BooleanField(required=False)
    push   = serializers.BooleanField(required=False)


class NotificationGlobalStatusSerializer(serializers.Serializer):
    status        = serializers.CharField(read_only=True)   # enabled | disabled | partial (based on preference.enabled)
    total         = serializers.IntegerField(read_only=True)
    enabled_count = serializers.IntegerField(read_only=True)
    channels      = serializers.DictField(read_only=True)   # per-channel aggregate: {"in_app": "enabled"|"disabled"|"partial", ...}


class NotificationGlobalStatusUpdateSerializer(serializers.Serializer):
    # Each channel is optional — unlisted channels are not modified (None = no-op)
    in_app = serializers.BooleanField(required=False)
    email  = serializers.BooleanField(required=False)
    sms    = serializers.BooleanField(required=False)
    push   = serializers.BooleanField(required=False)