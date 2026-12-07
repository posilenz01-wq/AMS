
"""
Main views for the RFID app.
"""
from django.utils.translation import gettext as _
from django.db.models import F
from django.utils.dateparse import parse_date

from rest_framework import viewsets, status, filters
from rest_framework import generics
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.utils.mixins import DeleteModelMixin
from apps.core.permissions.role_permissions import (
    HasReaderPermission,
    HasVehiclePermission,
)
from apps.assets.transfers.models import AssetTransferRequest
from apps.rfid.models import (
    Reader,
    Vehicle,
    MovementSession,
)
from apps.rfid.serializers import (
    ReaderSerializer,
    ReaderMobileListSerializer,
    ReaderMobileDropdownSerializer,
    ReaderWebDropdownSerializer,
    VehicleSerializer,
    VehicleMobileListSerializer,
    VehicleMobileDropdownSerializer,
    VehicleWebDropdownSerializer,
    MovementSessionSerializer,
)
from apps.rfid.filters import ReaderFilter
from apps.rfid.services.reader_mqtt_credential_service import (
    ReaderMqttCredentialError,
    ReaderMqttCredentialService,
)
from apps.core.pagination import StandardResultsSetPagination
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)
from apps.rfid.filters import VehicleFilter
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)



class ReaderViewSet(DeleteModelMixin, viewsets.ModelViewSet):
    """
    ViewSet for the Reader model.
    """
    queryset = Reader.objects.select_related('location', 'company', 'created_by', 'updated_by').filter(is_deleted=False).order_by('-created_at')
    table_config_name = 'rfid_reader'
    serializer_class = ReaderSerializer
    # Tenant isolation is enforced by ``get_queryset``/``perform_create`` using
    # the authenticated user's trusted company context.  Do not rely on a
    # client-supplied company header for Reader Master writes.
    permission_classes = [HasReaderPermission]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ReaderFilter
    search_fields = ['name', 'device_id', 'reader_type', 'location__name']
    ordering_fields = ['name', 'device_id', 'reader_type', 'location__name', 'created_at', 'updated_at']
    ordering = ['name']
    pagination_class = StandardResultsSetPagination


    def get_filter_backends(self):
        if self.request.query_params.get('cf') == 'true':
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = ReaderMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = ReaderMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = ReaderWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='mqtt-credentials')
    def mqtt_credentials(self, request, pk=None):
        """
        Revoke this reader's existing MQTT broker credential (if any) and
        provision a fresh one. Not router-registered (this app maps URLs
        explicitly, see urls.py) - the @action decorator here is for DRF's
        browsable-API self-description only; the actual route is
        readers/<uuid:pk>/mqtt-credentials/ in urls.py.
        """
        reader = self.get_object()
        try:
            reader = ReaderMqttCredentialService.generate_credentials(reader)
        except ReaderMqttCredentialError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        serializer = self.get_serializer(reader)
        return Response(serializer.data)

# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class ReaderDropdownListView(generics.ListAPIView):
    """
    List all readers.
    """

    permission_classes = [HasReaderPermission]

    serializer_class = ReaderSerializer
    queryset = Reader.objects.all().order_by("-created_at")
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["name", "device_id", "reader_type", "location__name"]
    ordering_fields = ['name', 'device_id', 'reader_type', 'location__name', 'created_at', 'updated_at']
    filterset_class = ReaderFilter

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile':
            if view == 'short':
                return ReaderMobileDropdownSerializer
            else:
                return ReaderMobileListSerializer
        else:
            return ReaderWebDropdownSerializer


class VehicleViewSet(DeleteModelMixin, viewsets.ModelViewSet):
    """
    ViewSet for the Vehicle model.
    """
    table_config_name = "vehicle"
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [HasVehiclePermission]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    filterset_class = VehicleFilter
    search_fields = ['name', 'registration_number', 'epc_id']
    ordering_fields = ['created_at']
    ordering = ['-updated_at']

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def list(self, request, *args, **kwargs):
        client = request.headers.get('requesting-client', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if dropdown:
                serializer = VehicleMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = VehicleMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = VehicleWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        """
        Check if the vehicle is available for transfer.
        """
        vehicle = self.get_object()

        # Check if vehicle has an active transfer
        active_transfers = AssetTransferRequest.objects.filter(
            vehicle=vehicle,
            status__in=['pending', 'in_transit']
        )

        is_available = not active_transfers.exists()

        data = {
            'id': str(vehicle.id),
            'name': vehicle.name,
            'registration_number': vehicle.registration_number,
            'is_available': is_available,
            'active_transfers': [
                {
                    'id': str(transfer.id),
                    'status': transfer.status,
                    'source_location': {
                        'id': str(transfer.source_location.id) if transfer.source_location else None,
                        'name': transfer.source_location.name if transfer.source_location else None
                    },
                    'destination_location': {
                        'id': str(transfer.destination_location.id) if transfer.destination_location else None,
                        'name': transfer.destination_location.name if transfer.destination_location else None
                    }
                }
                for transfer in active_transfers
            ]
        }

        return Response(data)

    @action(detail=True, methods=['get'], url_path='movement-sessions')
    def movement_sessions(self, request, pk=None):
        """
        The vehicle's RFID movement history - every MovementSession recorded
        against it (gate scans, unmatched ones included, and force-closed
        steps), newest first, paginated. Backs the Vehicle Movement History
        section on the vehicle detail page; replaces the removed
        VehicleMovement history endpoint (see the TODO(rfid-cleanup) note
        below). Optional filters: is_authorized (true/false) and
        start_date / end_date (YYYY-MM-DD, matched against scanned_at).
        A malformed filter value returns 400 instead of being ignored.
        """
        vehicle = self.get_object()
        params = request.query_params
        errors = {}

        is_authorized = None
        raw_is_authorized = params.get('is_authorized')
        if raw_is_authorized:
            if raw_is_authorized.lower() not in ('true', 'false'):
                errors['is_authorized'] = [_("Must be 'true' or 'false'.")]
            else:
                is_authorized = raw_is_authorized.lower() == 'true'

        dates = {}
        for name in ('start_date', 'end_date'):
            raw = params.get(name)
            if not raw:
                continue
            try:
                parsed = parse_date(raw)
            except ValueError:  # well-formed but impossible, e.g. 2026-02-30
                parsed = None
            if parsed is None:
                errors[name] = [_("Enter a valid date in YYYY-MM-DD format.")]
            else:
                dates[name] = parsed

        if errors:
            raise ValidationError(errors)

        sessions = MovementSession.objects.filter(vehicle=vehicle).select_related(
            'asset', 'vehicle', 'reader', 'reader__location', 'force_closed_by',
        ).order_by(F('scanned_at').desc(nulls_last=True), '-created_at')
        if is_authorized is not None:
            sessions = sessions.filter(is_authorized=is_authorized)
        if 'start_date' in dates:
            sessions = sessions.filter(scanned_at__date__gte=dates['start_date'])
        if 'end_date' in dates:
            sessions = sessions.filter(scanned_at__date__lte=dates['end_date'])

        page = self.paginate_queryset(sessions)
        if page is not None:
            serializer = MovementSessionSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = MovementSessionSerializer(sessions, many=True)
        return Response(serializer.data)


class VehicleDropdownListView(generics.ListAPIView):
    """
    List all vehicles for dropdown usage.
    """

    queryset = Vehicle.objects.all()
    permission_classes = [HasVehiclePermission]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = VehicleFilter
    search_fields = ['name', 'registration_number', 'epc_id']
    ordering_fields = ['created_at']
    ordering = ['-updated_at']
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        if client == 'mobile':
            return VehicleMobileDropdownSerializer
        return VehicleWebDropdownSerializer


# TODO(rfid-cleanup): AssetMovementViewSet (list/retrieve/asset_movements/transfer_movements/export)
# was removed along with the AssetMovement model it depended on. Asset movement history is
# intended to be rebuilt on top of `MovementSession` (see apps.rfid.models). The frontend still
# calls the old endpoints (frontend/src/store/api/movementHistoryApi.ts,
# frontend/src/pages/AssetManagement/AssetDetails/MovementHistory.tsx,
# frontend/src/components/assetTransfer/TransferDetail.tsx) — those need a replacement API before
# those screens will work again.


class VehicleAvailabilityView(APIView):
    """
    API view to check the availability of a vehicle.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, vehicle_id):
        """
        Get the availability status of a vehicle.
        """
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)

            # Check company permission
            if hasattr(vehicle, 'company') and request.user.company and vehicle.company != request.user.company:
                return Response(
                    {'error': _('You do not have permission to view this vehicle')},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Check if vehicle has an active transfer
            active_transfers = AssetTransferRequest.objects.filter(
                vehicle=vehicle,
                status__in=['pending', 'in_transit']
            )

            # TODO(rfid-cleanup): "current location from most recent scan" used to be derived
            # from the now-removed VehicleMovement model. Re-derive this from `MovementSession`
            # (apps.rfid.models) once vehicle movement sessions are populated by the scan
            # pipeline — until then this always reports `current_location: None`.
            current_location = None

            # Determine availability status
            is_available = not active_transfers.exists()

            # Prepare response data
            data = {
                'id': str(vehicle.id),
                'name': vehicle.name,
                'registration_number': vehicle.registration_number,
                'epc_id': vehicle.epc_id,
                'is_available': is_available,
                'current_location': current_location,
                'active_transfers': [
                    {
                        'id': str(transfer.id),
                        'status': transfer.status,
                        'source_location': {
                            'id': str(transfer.source_location.id) if transfer.source_location else None,
                            'name': transfer.source_location.name if transfer.source_location else None
                        },
                        'destination_location': {
                            'id': str(transfer.destination_location.id) if transfer.destination_location else None,
                            'name': transfer.destination_location.name if transfer.destination_location else None
                        },
                        'created_at': transfer.created_at.isoformat() if transfer.created_at else None,
                        'updated_at': transfer.updated_at.isoformat() if transfer.updated_at else None
                    }
                    for transfer in active_transfers
                ]
            }

            return Response(data)

        except Vehicle.DoesNotExist:
            return Response(
                {'error': _('Vehicle not found')},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# TODO(rfid-cleanup): VehicleMovementViewSet (list/retrieve/vehicle_movements/transfer_movements/
# export) and ActivityMovementViewSet (list/by_activity) were removed along with the
# VehicleMovement and AssetMovement models they depended on. Rebuild vehicle/activity movement
# history on top of `MovementSession` (see apps.rfid.models) — the frontend still calls the old
# endpoints (frontend/src/store/api/movementHistoryApi.ts,
# frontend/src/pages/AssetManagement/AssetDetails/MovementHistory.tsx,
# frontend/src/components/assetTransfer/TransferDetail.tsx,
# frontend/src/services/activityMovementService.ts) — those need a replacement API before those
# screens will work again. Vehicle-scoped history is now served by
# VehicleViewSet.movement_sessions (rfid/vehicles/<id>/movement-sessions/).
