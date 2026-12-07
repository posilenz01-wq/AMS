"""
API views for the table_config app.

TableSchemaView
    GET /api/v1/table-config/<table_name>/schema/
    Returns the full merged table config JSON for the given table.
    Merges the static TableConfig with the user's saved preference delta.

TablePreferenceView
    GET    /api/v1/table-config/<table_name>/preferences/   -> user's raw delta
    PATCH  /api/v1/table-config/<table_name>/preferences/   -> full-delta upsert (legacy compat)
    DELETE /api/v1/table-config/<table_name>/preferences/   -> reset to defaults

TablePreferenceOperationView
    GET   /api/v1/table-config/<table_name>/preferences/<operation>/
        -> merged (static + delta) projection for all columns: {col_key: effective_value}
    PATCH /api/v1/table-config/<table_name>/preferences/<operation>/
        -> bulk update: body is {col_key: value, ...}

TablePreferenceFieldOperationView
    PATCH /api/v1/table-config/<table_name>/preferences/<operation>/<field>/
        -> single-field update: body is {"value": <typed>}

Platform isolation
    All preference views read the ``requesting-client`` header to select the
    correct preference row.  ``"mobile"`` is treated as mobile; everything else
    (including absent) is normalised to ``"web"``.

All views:
  - Require only IsAuthenticated (no asset-level permission needed).
  - CompanyManager on UserTablePreference handles tenant isolation automatically.
  - Raise DRF exceptions (never Response({'error': ...})).
"""
import logging

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError

from apps.core.permissions.role_permissions import IsAuthenticated

from apps.table_config.models import UserTablePreference
from apps.table_config.serializers import (
    SingleFieldOperationSerializer,
    UserTablePreferenceSerializer,
)
from apps.table_config.services import preference_service
from apps.table_config.services.schema_generator import generate_table_schema

logger = logging.getLogger(__name__)


def _get_platform(request) -> str:
    """Normalise the requesting-client header to Platform.WEB or Platform.MOBILE."""
    from apps.table_config.models import UserTablePreference

    client = request.headers.get("requesting-client", "")
    return (
        UserTablePreference.Platform.MOBILE
        if client == UserTablePreference.Platform.MOBILE
        else UserTablePreference.Platform.WEB
    )


def _get_view_name(request) -> str:
    """Extract the optional ``?view=`` query param, defaulting to ``"default"``."""
    name = request.query_params.get("view", "default").strip()
    return name if name else "default"


class TableSchemaView(APIView):
    """
    GET /api/v1/table-config/<table_name>/schema/

    Returns the full table config JSON for *table_name*, with the authenticated
    user's saved preference delta (visible / order / width) already merged in.
    Platform is detected from the ``requesting-client`` header.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, table_name):
        platform = _get_platform(request)
        view_name = _get_view_name(request)
        schema = generate_table_schema(
            table_name=table_name,
            user=request.user,
            platform=platform,
            view_name=view_name,
        )
        return Response(schema, status=status.HTTP_200_OK)


class TablePreferenceView(APIView):
    """
    Manages the user's full column preference delta for a specific table.

    GET    -> returns existing raw delta (empty dict if no saved preferences)
    PATCH  -> merges incoming delta onto existing preferences (upsert, legacy compat)
    DELETE -> removes the preference record, resetting columns to defaults

    Platform is detected from the ``requesting-client`` header.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, table_name):
        platform = _get_platform(request)
        view_name = _get_view_name(request)
        pref = UserTablePreference.objects.filter(
            user=request.user,
            table_name=table_name,
            platform=platform,
            view_name=view_name,
        ).first()

        if pref is None:
            return Response({}, status=status.HTTP_200_OK)

        return Response(UserTablePreferenceSerializer(pref).data, status=status.HTTP_200_OK)

    def patch(self, request, table_name):
        platform = _get_platform(request)
        view_name = _get_view_name(request)
        pref, _ = UserTablePreference.objects.get_or_create(
            user=request.user,
            table_name=table_name,
            platform=platform,
            view_name=view_name,
            defaults={"preferences": {}},
        )

        incoming = request.data.get("preferences", request.data)
        merged = {**pref.preferences, **incoming}

        serializer = UserTablePreferenceSerializer(
            pref, data={"preferences": merged}, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, table_name):
        platform = _get_platform(request)
        view_name = _get_view_name(request)
        deleted_count = preference_service.reset_preference(
            user=request.user,
            table_name=table_name,
            platform=platform,
            view_name=view_name,
        )

        if not deleted_count:
            raise NotFound(f"No saved preferences found for table '{table_name}'.")

        return Response(status=status.HTTP_204_NO_CONTENT)


class TablePreferenceOperationView(APIView):
    """
    GET   /<table_name>/preferences/<operation>/
        Returns a merged flat projection {col_key: effective_value} for all
        columns.  Useful for column-toggle menus (visibility), bulk width/order
        displays, etc.  Merges static registry defaults with the saved delta.

    PATCH /<table_name>/preferences/<operation>/
        Bulk-update overrides.  Body: {col_key: value, ...}
        For ``order``, sibling positions are atomically renumbered.

    Valid operations: ``visibility``, ``width``, ``order``
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, table_name, operation):
        if operation not in preference_service.VALID_OPERATIONS:
            raise ValidationError(
                f"Invalid operation '{operation}'. "
                f"Allowed: {sorted(preference_service.VALID_OPERATIONS)}."
            )

        platform = _get_platform(request)
        view_name = _get_view_name(request)
        merged = preference_service.get_merged_operation(
            user=request.user,
            table_name=table_name,
            platform=platform,
            operation=operation,
            view_name=view_name,
        )
        return Response(merged, status=status.HTTP_200_OK)

    def patch(self, request, table_name, operation):
        if operation not in preference_service.VALID_OPERATIONS:
            raise ValidationError(
                f"Invalid operation '{operation}'. "
                f"Allowed: {sorted(preference_service.VALID_OPERATIONS)}."
            )

        platform = _get_platform(request)
        view_name = _get_view_name(request)
        pref = preference_service.apply_bulk(
            user=request.user,
            table_name=table_name,
            platform=platform,
            operation=operation,
            values_dict=request.data,
            view_name=view_name,
        )
        return Response(UserTablePreferenceSerializer(pref).data, status=status.HTTP_200_OK)


class TablePreferenceFieldOperationView(APIView):
    """
    PATCH /<table_name>/preferences/<operation>/<field>/

    Single-field update.  Body: ``{"value": <typed>}``

    For ``visibility`` the value must be a boolean.
    For ``width`` / ``order`` the value must be an integer.
    For ``order``, all sibling columns are renumbered atomically.

    Valid operations: ``visibility``, ``width``, ``order``
    """

    permission_classes = [IsAuthenticated]

    def patch(self, request, table_name, operation, field):
        if operation not in preference_service.VALID_OPERATIONS:
            raise ValidationError(
                f"Invalid operation '{operation}'. "
                f"Allowed: {sorted(preference_service.VALID_OPERATIONS)}."
            )

        serializer = SingleFieldOperationSerializer(
            data=request.data,
            context={"operation": operation},
        )
        serializer.is_valid(raise_exception=True)
        value = serializer.validated_data["value"]

        platform = _get_platform(request)
        view_name = _get_view_name(request)
        pref = preference_service.apply_single_field(
            user=request.user,
            table_name=table_name,
            platform=platform,
            operation=operation,
            field_key=field,
            value=value,
            view_name=view_name,
        )
        return Response(UserTablePreferenceSerializer(pref).data, status=status.HTTP_200_OK)


class TableViewListView(APIView):
    """
    GET /api/v1/table-config/<table_name>/views/

    Returns the list of named view slots saved for the authenticated user for
    this table and platform.  The ``"default"`` view is always a valid (implicit)
    slot even if no row has been persisted for it yet.

    Response
    --------
    [
        {"view_name": "default"},
        {"view_name": "By Location"},
        ...
    ]
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, table_name):
        platform = _get_platform(request)
        names = preference_service.list_views(
            user=request.user,
            table_name=table_name,
            platform=platform,
        )
        return Response(
            [{"view_name": n} for n in names],
            status=status.HTTP_200_OK,
        )


class TableViewCloneView(APIView):
    """
    POST /api/v1/table-config/<table_name>/views/clone/

    Clones the preference delta of *source_view* into a new *target_view* row.
    The clone is scoped to the authenticated user, this table, and the current
    platform (detected via the ``requesting-client`` header).

    Request body
    ------------
    {
        "source_view": "default",   // view to copy from (any existing view name)
        "target_view": "By Location" // new view name (non-empty, not "default")
    }

    Response
    --------
    The newly created ``UserTablePreference`` row (serialized).

    Errors
    ------
    400  target_view is empty, equals "default", or already exists.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, table_name):
        source_view = request.data.get("source_view", "default")
        target_view = request.data.get("target_view", "")

        platform = _get_platform(request)
        new_pref = preference_service.clone_view(
            user=request.user,
            table_name=table_name,
            platform=platform,
            source_view=source_view,
            target_view=target_view,
        )
        return Response(
            UserTablePreferenceSerializer(new_pref).data,
            status=status.HTTP_201_CREATED,
        )


class TableViewDeleteView(APIView):
    """
    DELETE /api/v1/table-config/<table_name>/views/<view_name>/

    Deletes the named view preference row for the authenticated user.

    Rules
    -----
    - The ``"default"`` view cannot be deleted (returns 400).
    - Returns 404 if the named view does not exist.
    - Returns 204 on success.
    """

    permission_classes = [IsAuthenticated]

    def delete(self, request, table_name, view_name):
        platform = _get_platform(request)
        preference_service.delete_view(
            user=request.user,
            table_name=table_name,
            platform=platform,
            view_name=view_name,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmptyOptionsView(APIView):
    """
    GET /api/v1/table-config/empty-options/

    Stub endpoint that returns an empty paginated list.

    Used as the ``api_datasource`` fallback when a FK model''s real dropdown
    endpoint is not yet registered in ``_FK_API_MAP`` in resolvers.py.
    The async-select widget on the frontend renders without errors — it simply
    shows no options.

    Query params
    ------------
    model : str (optional)
        The Django model class name that triggered the fallback.  Logged at
        WARNING level so developers know which entry to add to ``_FK_API_MAP``.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        model_name = request.query_params.get("model", "")
        if model_name:
            logger.warning(
                "table_config: empty-options called for model '%s' — "
                "add it to _FK_API_MAP in resolvers.py to supply real data.",
                model_name,
            )
        return Response(
            {"count": 0, "next": None, "previous": None, "results": []},
            status=status.HTTP_200_OK,
        )
