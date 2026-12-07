import pytest
from apps.multi_tenancy.testing import TEST_TENANT_DB_ALIAS, TEST_TENANT_ID
from django.utils import timezone

from apps.company.models import Company
from apps.reporting.api.dashboard import ChartDataAPIView, DashboardSummaryMetricsAPIView
from apps.workflows.enums import EntityType, EventType, WorkflowPriority
from apps.workflows.models import ApprovalLevel, WorkflowTemplate
from apps.workflows.models_transaction import (
    ApprovalStatus,
    ApprovalTask,
    WorkflowStatus,
    WorkflowTransaction,
)


@pytest.fixture(autouse=True)
def company(db):
    # BaseModel rows default company_id to the active tenant id.
    return Company.objects.get_or_create(
        id=TEST_TENANT_ID,
        defaults={"name": "Test Company"},
    )[0]


@pytest.fixture
def initiator(db, django_user_model):
    return django_user_model.objects.create_user(
        email="initiator@example.com",
        password="pass1234",
        first_name="Init",
        last_name="User",
    )


def _template(name, entity_type=EntityType.ASSET):
    return WorkflowTemplate.objects.create(
        name=name,
        entity_type=entity_type,
        event_type=EventType.CREATE,
        priority=WorkflowPriority.MEDIUM,
    )


def _transaction(template, initiator, status, completion_date=None):
    return WorkflowTransaction.objects.create(
        transaction_id=f"WF-{WorkflowTransaction.objects.count() + 1}",
        workflow_template=template,
        initiator=initiator,
        status=status,
        form_data={},
        completion_date=completion_date,
    )


def _task(transaction, level, status):
    return ApprovalTask.objects.create(
        workflow_transaction=transaction,
        approval_level=level,
        status=status,
    )


@pytest.mark.django_db(databases=["default", TEST_TENANT_DB_ALIAS])
class TestApprovedWorkflowsOnDashboard:
    """VAMSG-1759: approved workflows were missing from the dashboard."""

    def test_summary_counts_completed_workflows_as_approved(self, initiator):
        template = _template("Asset create")
        _transaction(template, initiator, WorkflowStatus.COMPLETED, completion_date=timezone.now())
        _transaction(template, initiator, WorkflowStatus.APPROVED, completion_date=timezone.now())
        _transaction(template, initiator, WorkflowStatus.IN_PROGRESS)
        _transaction(template, initiator, WorkflowStatus.REJECTED, completion_date=timezone.now())

        summary = DashboardSummaryMetricsAPIView().get_dashboard_summary_metrics(user=initiator)

        assert summary["workflow_summary"]["approved_this_month"] == 2

    def test_summary_excludes_workflows_completed_in_previous_months(self, initiator):
        template = _template("Asset create")
        _transaction(
            template, initiator, WorkflowStatus.COMPLETED,
            completion_date=timezone.now() - timezone.timedelta(days=62),
        )

        summary = DashboardSummaryMetricsAPIView().get_dashboard_summary_metrics(user=initiator)

        assert summary["workflow_summary"]["approved_this_month"] == 0

    def test_pending_and_approved_chart_counts_workflows_per_entity_type(self, initiator):
        # Two templates share an entity type and must merge into one bar.
        first = _template("Asset create A")
        second = _template("Asset create B")
        level = ApprovalLevel.objects.create(workflow_template=first, level=1)
        second_level = ApprovalLevel.objects.create(workflow_template=second, level=1)

        # Multi-level approval: two approved tasks, but only one approved workflow.
        done = _transaction(first, initiator, WorkflowStatus.COMPLETED, completion_date=timezone.now())
        _task(done, level, ApprovalStatus.APPROVED)
        _task(done, level, ApprovalStatus.APPROVED)

        _transaction(second, initiator, WorkflowStatus.COMPLETED, completion_date=timezone.now())

        open_tx = _transaction(second, initiator, WorkflowStatus.IN_PROGRESS)
        _task(open_tx, second_level, ApprovalStatus.PENDING)

        chart = ChartDataAPIView().get_pendingWorkflow_approvedworkflow_data()

        assert chart == [
            {"label": EntityType.ASSET, "total_pending": 1, "total_approved": 2},
        ]

    def test_pending_and_approved_chart_keeps_approved_only_entity_types(self, initiator):
        template = _template("Asset create")
        _transaction(template, initiator, WorkflowStatus.COMPLETED, completion_date=timezone.now())

        chart = ChartDataAPIView().get_pendingWorkflow_approvedworkflow_data()

        assert chart == [
            {"label": EntityType.ASSET, "total_pending": 0, "total_approved": 1},
        ]
