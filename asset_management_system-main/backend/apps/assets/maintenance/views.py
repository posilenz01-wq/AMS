"""
API views for the maintenance app.
"""

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.permissions.role_permissions import (
    IsMaintenanceManager,
)


# These are skeleton views that will be implemented when models are created
class MaintenanceScheduleListCreateView(generics.ListCreateAPIView):
    """
    List all maintenance schedules or create a new one.
    """

    permission_classes = [IsMaintenanceManager]
    # serializer_class = MaintenanceScheduleSerializer
    # queryset = MaintenanceSchedule.objects.all()


class MaintenanceScheduleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a maintenance schedule.
    """

    permission_classes = [IsMaintenanceManager]
    # serializer_class = MaintenanceScheduleSerializer
    # queryset = MaintenanceSchedule.objects.all()


class MaintenanceTaskListCreateView(generics.ListCreateAPIView):
    """
    List all maintenance tasks or create a new one.
    """

    permission_classes = [IsMaintenanceManager]
    # serializer_class = MaintenanceTaskSerializer
    # queryset = MaintenanceTask.objects.all()


class MaintenanceTaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a maintenance task.
    """

    permission_classes = [IsMaintenanceManager]
    # serializer_class = MaintenanceTaskSerializer
    # queryset = MaintenanceTask.objects.all()


class MaintenanceTaskCompleteView(APIView):
    """
    Mark a maintenance task as complete.
    """

    permission_classes = [IsMaintenanceManager]

    def put(self, request, pk):
        """
        Mark a maintenance task as complete.

        Args:
            request: The request object.
            pk: The primary key of the maintenance task.

        Returns:
            Response: A DRF Response object.
        """
        # Implementation will be added when models are created
        return Response(
            {"detail": "Not implemented yet"}, status=status.HTTP_501_NOT_IMPLEMENTED
        )
