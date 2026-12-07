import uuid
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.core.permissions.role_permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils.translation import gettext_lazy as _
from apps.core.permissions import IsStaffUser

from apps.transactions.models import Transaction, TransactionType
from apps.transactions.serializers import TransactionSerializer, TransactionTypeSerializer
from apps.core.pagination import StandardResultsSetPagination



class TransactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing transactions.

    Provides CRUD operations for transactions with advanced filtering capabilities.
    """

    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["transaction_type", "status", "related_asset"]
    search_fields = [
        "description",
        "related_asset__asset_name",
        "related_asset__asset_tag",
    ]
    ordering_fields = ["date", "amount", "created_at", "updated_at"]
    ordering = ["-date"]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """
        Customize the queryset based on query parameters.
        """
        queryset = super().get_queryset()

        # Filter by date range
        start_date = self.request.query_params.get("start_date", None)
        end_date = self.request.query_params.get("end_date", None)

        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)

        # Filter by transaction type
        transaction_type = self.request.query_params.get("transaction_type", None)
        if transaction_type:
            # Check if it's a UUID (id) or a string (name)
            try:
                uuid.UUID(transaction_type)
                queryset = queryset.filter(transaction_type__id=transaction_type)
            except ValueError:
                queryset = queryset.filter(transaction_type__name=transaction_type)

        # Filter by related asset
        asset_id = self.request.query_params.get("asset_id", None)
        if asset_id:
            queryset = queryset.filter(related_asset__id=asset_id)

        # Filter by status
        status = self.request.query_params.get("status", None)
        if status:
            queryset = queryset.filter(status=status)

        # Filter by created_by
        created_by = self.request.query_params.get("created_by", None)
        if created_by:
            queryset = queryset.filter(created_by__username=created_by)

        return queryset

    def get_permissions(self):
        """
        Set custom permissions based on the action.
        """
        if self.action in ["create", "update", "partial_update", "destroy"]:
            self.permission_classes = [IsAuthenticated, IsStaffUser]
        elif self.action in ["complete", "cancel"]:
            self.permission_classes = [IsAuthenticated, IsStaffUser]
        return super().get_permissions()

    def perform_create(self, serializer):
        """
        Set the created_by and updated_by fields when creating a transaction.
        """
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        """
        Set the updated_by field when updating a transaction.
        """
        serializer.save(updated_by=self.request.user)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """
        Mark a transaction as completed.
        """
        transaction = self.get_object()

        if transaction.status == Transaction.STATUS_COMPLETED:
            return Response(
                {"detail": _("Transaction is already completed.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if transaction.status == Transaction.STATUS_CANCELLED:
            return Response(
                {"detail": _("Cannot complete a cancelled transaction.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update the transaction status
        transaction.status = Transaction.STATUS_COMPLETED
        transaction.updated_by = request.user
        transaction.save()

        # Here you would implement any business logic related to completing a transaction
        # For example, updating asset status, location, etc.

        serializer = self.get_serializer(transaction)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """
        Mark a transaction as cancelled.
        """
        transaction = self.get_object()

        if transaction.status == Transaction.STATUS_CANCELLED:
            return Response(
                {"detail": _("Transaction is already cancelled.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if transaction.status == Transaction.STATUS_COMPLETED:
            return Response(
                {"detail": _("Cannot cancel a completed transaction.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update the transaction status
        transaction.status = Transaction.STATUS_CANCELLED
        transaction.updated_by = request.user
        transaction.save()

        # Here you would implement any business logic related to cancelling a transaction

        serializer = self.get_serializer(transaction)
        return Response(serializer.data)


class TransactionTypeViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing transaction types.

    Provides CRUD operations for transaction types with filtering and search capabilities.
    """

    queryset = TransactionType.objects.all()
    serializer_class = TransactionTypeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["is_active"]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "updated_at"]
    ordering = ["name"]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """
        Customize the queryset based on query parameters.
        """
        queryset = super().get_queryset()

        # Filter by name
        name = self.request.query_params.get("name", None)
        if name:
            queryset = queryset.filter(name__icontains=name)

        # Filter by created_by
        created_by = self.request.query_params.get("created_by", None)
        if created_by:
            queryset = queryset.filter(created_by__username=created_by)

        return queryset

    def get_permissions(self):
        """
        Set custom permissions based on the action.
        """
        if self.action in ["create", "update", "partial_update", "destroy", "toggle_active"]:
            self.permission_classes = [IsAuthenticated, IsStaffUser]
        return super().get_permissions()

    def perform_create(self, serializer):
        """
        Set the created_by and updated_by fields when creating a transaction type.
        """
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        """
        Set the updated_by field when updating a transaction type.
        """
        serializer.save(updated_by=self.request.user)

    @action(detail=True, methods=["patch"])
    def toggle_active(self, request, pk=None):
        """
        Toggle the is_active status of a transaction type.
        """
        transaction_type = self.get_object()
        transaction_type.is_active = not transaction_type.is_active
        transaction_type.updated_by = request.user
        transaction_type.save()

        serializer = self.get_serializer(transaction_type)
        return Response(serializer.data)
