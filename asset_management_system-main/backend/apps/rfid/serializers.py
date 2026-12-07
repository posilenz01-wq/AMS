"""
Serializers for the RFID app.
"""
from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.assets.serializers import AssetSerializer, AssetWebDropdownSerializer
from apps.assets.manufacturers.serializers import ManufacturerWebDropdownSerializer
from apps.master.serializers import LocationWebDropdownSerializer, ModelWebDropdownSerializer
# Remove circular import
# from apps.assets.transfers.serializers import AssetTransferRequestSerializer
from apps.schedule.serializers import ActivityCostSerializer as ActivitySerializer

from apps.rfid.models import (
    Reader,
    Vehicle,
    RFIDTransaction,
    MovementSession,
)
from apps.core.utils.mixins import ReadOnlySerializerMixin, BulkCreateModeMixin
from apps.users.serializers import UserDropDownSerializer


class ReaderSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Reader model.

    ``company`` is read-only for the normal Add/Edit screens (a client must
    never reassign a reader's tenant), but ``BulkCreateModeMixin`` swaps it
    for a writable UUID field when ``context['bulk_mode']`` is set, so the
    generic bulk-upload engine (which injects the uploading company's id into
    every row, see ``apps/bulk_uploads/tasks.py``) can still populate it.
    """
    # ``location_mapping`` belongs to the floor-plan integration.  Reader Master
    # deliberately exposes only the reader's ordinary Location Master relation.
    location_detail = LocationWebDropdownSerializer(source='location', read_only=True)
    reader_type_display = serializers.CharField(source='get_reader_type_display', read_only=True)
    mqtt_config = serializers.SerializerMethodField(read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    updated_by_detail = UserDropDownSerializer(source='updated_by', read_only=True)

    class Meta:
        model = Reader
        fields = [
            'id', 'name', 'device_id', 'description',
            'scan_interval', 'debounce_time', 'threshold_time',
            'config', 'mqtt_config', 'location', 'location_detail', 'reader_type', 'reader_type_display',
            'is_deleted', 'last_seen', 'company', 'created_at', 'updated_at', 'created_by', 'created_by_detail', 'updated_by', 'updated_by_detail'
        ]
        read_only_fields = [
            'company', 'config', 'is_deleted', 'last_seen',
            'created_at', 'updated_at', 'mqtt_config',
            'created_by', 'created_by_detail', 'updated_by', 'updated_by_detail',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.context.get('bulk_mode', False):
            self.setup_bulk_mode()

    def get_mqtt_config(self, obj):
        return obj.mqtt_config

    def validate_device_id(self, value):
        """
        Capped well under the model's max_length=100: the MQTT topic
        (ams/t/{tenant_uuid}/r/{device_id}, or .../ry for the reply topic -
        see Reader.mqtt_config) has to fit inside some reader firmware's
        hard ~64-character limit. 16 is the most device_id can be while
        still leaving room for the longer of the two topics: 6 ("ams/t/") +
        36 (tenant UUID) + 3 ("/r/") + 16 + 3 ("/ry") = 64.
        """
        if value and len(value) > 16:
            raise serializers.ValidationError(
                _('Device ID must be at most 16 characters long.')
            )
        return value

    def validate(self, args):
        """
        Validate the reader data.
        """

        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get("bulk_mode", False):
            args = super().validate(args)

        return args

    def create(self, validated_data):
        user = self.context['request'].user
        if user and user.is_authenticated:
            validated_data['created_by'] = user
            validated_data['updated_by'] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        user = self.context['request'].user
        if user and user.is_authenticated:
            validated_data['updated_by'] = user
        return super().update(instance, validated_data)


class ReaderMobileListSerializer(ReaderSerializer):
    class Meta(ReaderSerializer.Meta):
        fields = ['id', 'name', 'device_id', 'reader_type', 'reader_type_display', 'location_detail', 'mqtt_config']


class ReaderMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Reader
        fields = ['id', 'name', 'device_id', 'reader_type']


class ReaderWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Reader
        fields = ['id', 'name']


class VehicleWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id, name and registration number.
    """

    class Meta:
        model = Vehicle
        fields = ["id", "name", "registration_number"]


class VehicleSerializer(BulkCreateModeMixin, serializers.ModelSerializer):
    """
    Serializer for the Vehicle model.

    ``company`` is read-only for the normal Add/Edit screens (a client must
    never reassign a vehicle's tenant), but ``BulkCreateModeMixin`` swaps it
    for a writable UUID field when ``context['bulk_mode']`` is set, so the
    generic bulk-upload engine (which injects the uploading company's id into
    every row, see ``apps/bulk_uploads/tasks.py``) can still populate it.
    """
    manufacturer_detail = ManufacturerWebDropdownSerializer(source='manufacturer', read_only=True)
    model_detail = ModelWebDropdownSerializer(source='model', read_only=True)
    company_detail = serializers.CharField(source='company.name', read_only=True)

    class Meta:
        model = Vehicle
        fields = [
            'id', 'name', 'registration_number', 'manufacturer', 'manufacturer_detail',
            'model', 'model_detail', 'description', 'epc_id', 'company', 'company_detail',
            'created_at', 'updated_at', 'created_by', 'updated_by'
        ]
        read_only_fields = ['created_at', 'updated_at', 'company']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.context.get('bulk_mode', False):
            self.setup_bulk_mode()

    def validate(self, data):
        # This if statement is used for UUID to instance conversion for bulk upload (don't remove)
        if self.context.get('bulk_mode', False):
            data = super().validate(data)

        # Validate model belongs to manufacturer
        model = data.get('model')
        manufacturer = data.get('manufacturer')

        if model and manufacturer and model.manufacturer_id != manufacturer.id:
            raise serializers.ValidationError({
                'model': f'The selected model "{model.name}" does not belong to the selected manufacturer "{manufacturer.name}".'
            })

        return data


class VehicleMobileListSerializer(VehicleSerializer):
    """
    Trimmed serializer for the mobile client's vehicle list.
    """

    class Meta(VehicleSerializer.Meta):
        fields = [
            'id', 'name', 'registration_number', 'manufacturer', 'manufacturer_detail',
            'model', 'model_detail', 'epc_id'
        ]


class VehicleMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id, name and registration number.
    """

    class Meta:
        model = Vehicle
        fields = ["id", "name", "registration_number"]


class VehicleAvailabilitySerializer(serializers.Serializer):
    """
    Serializer for vehicle availability information.
    """
    vehicle_id = serializers.UUIDField()
    available = serializers.BooleanField()
    active_transfer = serializers.DictField(
        child=serializers.CharField(),
        allow_null=True
    )


class RFIDTransactionLogSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the RFIDTransaction model.
    """

    class Meta:
        model = RFIDTransaction
        fields = [
            'id',
            'epc_id',
            'reader',
            'last_processed_at',
            'scanned_at',
        ]
        read_only_fields = ['scanned_at']


class MovementSessionReaderDetailSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Minimal reader context for a MovementSession row - just enough to show
    where a scan happened, without ReaderSerializer's mqtt_config
    computation (unnecessary on every row of a movement-session list).
    """
    reader_type_display = serializers.CharField(source='get_reader_type_display', read_only=True)
    location_detail = LocationWebDropdownSerializer(source='location', read_only=True)

    class Meta:
        model = Reader
        fields = ['id', 'name', 'reader_type', 'reader_type_display', 'location_detail']


class MovementSessionSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Standard serializer for MovementSession - the RFID checkin/checkout
    audit trail (including force-closed steps) shared by transfers and
    activities. entity_type/entity_id (the GenericForeignKey) are
    deliberately left off: callers query this scoped to one entity already
    (e.g. AssetTransferRequestViewSet.movement_sessions), so echoing them
    back on every row would be redundant.
    """
    asset_detail = AssetWebDropdownSerializer(source='asset', read_only=True)
    vehicle_detail = VehicleWebDropdownSerializer(source='vehicle', read_only=True)
    reader_detail = MovementSessionReaderDetailSerializer(source='reader', read_only=True)
    movement_type_display = serializers.CharField(source='get_movement_type_display', read_only=True)
    movement_status_display = serializers.CharField(source='get_movement_status_display', read_only=True)
    force_closed_by_detail = UserDropDownSerializer(source='force_closed_by', read_only=True)

    class Meta:
        model = MovementSession
        fields = [
            'id',
            'asset', 'asset_detail',
            'vehicle', 'vehicle_detail',
            'movement_type', 'movement_type_display',
            'movement_status', 'movement_status_display',
            'reader', 'reader_detail',
            'is_authorized',
            'scanned_at',
            'force_closed_by', 'force_closed_by_detail',
            'force_closure_comments',
            'created_at',
        ]
