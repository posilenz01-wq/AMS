"""
Tests for the depreciation analytics dashboard endpoint when no snapshot exists.
"""

from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.assets.depreciations.views import DepreciationReportViewSet


class AnalyticsDashboardNoSnapshotTestCase(SimpleTestCase):
    """
    The dashboard must not answer 404 before the first snapshot is generated.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = DepreciationReportViewSet.as_view({"post": "analytics_dashboard"})
        self.user = SimpleNamespace(is_authenticated=True, is_active=True, pk=None, id=None)

    def _post(self):
        request = self.factory.post(
            "/api/v1/assets/depreciations/reports/analytics-dashboard/", {}, format="json"
        )
        force_authenticate(request, user=self.user)
        return self.view(request)

    @patch("apps.assets.depreciations.views.DepreciationDashboardAnalytics.objects")
    def test_no_snapshot_returns_200_with_empty_dashboard(self, mock_objects):
        mock_objects.order_by.return_value.first.return_value = None

        response = self._post()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        data = response.data["data"]
        self.assertFalse(data["has_snapshot"])
        self.assertEqual(data["total_assets"], 0)
        self.assertEqual(data["depreciated_assets"], 0)
        self.assertEqual(data["summary_formatted"]["total_nbv"], "0")
        self.assertEqual(data["summary_formatted"]["total_accumulated_depreciation"], "0")
        self.assertEqual(data["monthly_depreciation_trend"], [])
        self.assertEqual(data["depreciation_by_category"], [])
        self.assertEqual(data["depreciation_by_location"], [])
        self.assertEqual(data["nbv_distribution"], [])

    @patch("apps.assets.depreciations.views.DepreciationDashboardAnalyticsSerializer")
    @patch("apps.assets.depreciations.views.DepreciationDashboardAnalytics.objects")
    def test_existing_snapshot_is_flagged(self, mock_objects, mock_serializer):
        snapshot = SimpleNamespace(
            total_assets=7, active_assets=7, depreciated_assets=2,
            total_nbv=1000, total_accumulated_depreciation=500,
        )
        mock_objects.order_by.return_value.first.return_value = snapshot
        mock_serializer.return_value.data = {
            "id": "snap-1", "total_assets": 7, "depreciated_assets": 2,
            "monthly_depreciation_trend": [], "depreciation_by_category": [],
            "depreciation_by_location": [], "nbv_distribution": [],
        }

        response = self._post()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["has_snapshot"])
        self.assertEqual(response.data["data"]["id"], "snap-1")
        self.assertEqual(response.data["data"]["summary_formatted"]["total_assets"], "7 assets")
