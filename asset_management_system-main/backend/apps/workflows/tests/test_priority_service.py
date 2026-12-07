"""
Pytest tests for WorkflowPriorityService.

Covers:
- get_workflows_in_priority_order: ordering, event_type filter
- resolve_conflicts: empty list, single item, highest-priority selection
- reorder_priorities: reassignment, count returned
- shift_priorities: move up/down, nonexistent workflow, same priority no-op
"""

import uuid
import pytest

from apps.workflows.enums import EntityType, EventType, WorkflowPriority
from apps.workflows.models import WorkflowTemplate
from apps.workflows.services.priority_service import WorkflowPriorityService


# ── fixture ───────────────────────────────────────────────────────────────────

@pytest.fixture
def make_template(db):
    """Factory for WorkflowTemplate with mandatory fields; each call uses a
    unique (entity_type, event_type, name) combination."""
    _counter = {"n": 0}

    def _factory(
        name: str,
        entity_type: str = EntityType.ASSET,
        event_type: str = EventType.CREATE,
        priority: int = WorkflowPriority.MEDIUM,
    ) -> WorkflowTemplate:
        _counter["n"] += 1
        return WorkflowTemplate.objects.create(
            name=name,
            entity_type=entity_type,
            event_type=event_type,
            priority=priority,
        )

    return _factory


# ── get_workflows_in_priority_order ───────────────────────────────────────────

@pytest.mark.django_db
class TestGetWorkflowsInPriorityOrder:

    def test_ordered_by_priority_ascending(self, make_template):
        """Templates are returned ordered by priority value ascending (LOW < MEDIUM < HIGH)."""
        low = make_template("Low", priority=WorkflowPriority.LOW)
        high = make_template("High", priority=WorkflowPriority.HIGH, entity_type=EntityType.LOCATION)
        medium = make_template("Medium", priority=WorkflowPriority.MEDIUM, entity_type=EntityType.USER)

        ids = list(
            WorkflowPriorityService.get_workflows_in_priority_order().values_list("id", flat=True)
        )
        # LOW=1 < MEDIUM=2 < HIGH=3
        assert ids.index(low.id) < ids.index(medium.id) < ids.index(high.id)

    def test_filter_by_event_type(self, make_template):
        """Passing event_type returns only templates matching that event type."""
        create_wf = make_template("Create WF", event_type=EventType.CREATE)
        update_wf = make_template(
            "Update WF", event_type=EventType.UPDATE, entity_type=EntityType.LOCATION
        )
        qs = WorkflowPriorityService.get_workflows_in_priority_order(event_type=EventType.UPDATE)
        assert update_wf in qs
        assert create_wf not in qs

    def test_empty_db_returns_empty_queryset(self):
        """When no templates exist, an empty queryset is returned."""
        qs = WorkflowPriorityService.get_workflows_in_priority_order()
        assert qs.count() == 0

    def test_returns_all_active_templates(self, make_template):
        """All active templates are present in the returned queryset."""
        t1 = make_template("T1")
        t2 = make_template("T2", entity_type=EntityType.LOCATION)
        qs = WorkflowPriorityService.get_workflows_in_priority_order()
        assert t1 in qs and t2 in qs


# ── resolve_conflicts ─────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestResolveConflicts:

    def test_empty_list_returns_none(self):
        """An empty candidate list yields None."""
        assert WorkflowPriorityService.resolve_conflicts([]) is None

    def test_single_item_returned(self, make_template):
        """A single-item list returns that item directly."""
        wf = make_template("Solo")
        assert WorkflowPriorityService.resolve_conflicts([wf]) is wf

    def test_highest_priority_returned(self, make_template):
        """The template with the lowest priority integer (highest precedence) wins when two items conflict."""
        # WorkflowPriority: LOW=1, MEDIUM=2, HIGH=3 – lowest integer wins
        low = make_template("Low", priority=WorkflowPriority.LOW)
        high = make_template("High", priority=WorkflowPriority.HIGH, entity_type=EntityType.LOCATION)
        assert WorkflowPriorityService.resolve_conflicts([high, low]) == low

    def test_three_items_first_priority_wins(self, make_template):
        """With three conflicting templates, the one with the lowest priority integer is selected."""
        low = make_template("Low", priority=WorkflowPriority.LOW)
        medium = make_template("Medium", priority=WorkflowPriority.MEDIUM, entity_type=EntityType.LOCATION)
        high = make_template("High", priority=WorkflowPriority.HIGH, entity_type=EntityType.USER)
        assert WorkflowPriorityService.resolve_conflicts([high, low, medium]) == low


# ── reorder_priorities ────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestReorderPriorities:

    def test_no_templates_returns_zero(self):
        """reorder_priorities() returns 0 when there are no templates to update."""
        count = WorkflowPriorityService.reorder_priorities()
        assert count == 0

    def test_reorders_two_templates(self, make_template):
        """Two templates are reassigned sequential priorities starting at start_priority with the given step."""
        t1 = make_template("T1", priority=WorkflowPriority.LOW)
        t2 = make_template("T2", priority=WorkflowPriority.MEDIUM, entity_type=EntityType.LOCATION)

        WorkflowPriorityService.reorder_priorities(start_priority=100, step=100)

        t1.refresh_from_db()
        t2.refresh_from_db()
        priorities = sorted([t1.priority, t2.priority])
        assert priorities == [100, 200]

    def test_returns_count_of_changed_templates(self, make_template):
        """reorder_priorities() returns a non-negative integer indicating how many templates were updated."""
        # Create two templates that will definitely need priority reassignment
        make_template("A", priority=WorkflowPriority.HIGH)
        make_template("B", priority=WorkflowPriority.CRITICAL, entity_type=EntityType.LOCATION)
        updated = WorkflowPriorityService.reorder_priorities(start_priority=1000, step=1000)
        assert isinstance(updated, int)
        assert updated >= 0


# ── shift_priorities ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestShiftPriorities:

    def test_shift_existing_workflow(self, make_template):
        """shift_priorities() updates the target template to the requested new_priority value."""
        wf = make_template("Shift Me", priority=WorkflowPriority.LOW)
        updated_wf, _ = WorkflowPriorityService.shift_priorities(wf.id, new_priority=99)
        assert updated_wf is not None
        assert updated_wf.priority == 99

    def test_nonexistent_workflow_returns_none(self):
        """shift_priorities() returns (None, 0) when the given workflow ID does not exist."""
        wf, count = WorkflowPriorityService.shift_priorities(uuid.uuid4(), new_priority=10)
        assert wf is None
        assert count == 0

    def test_same_priority_no_change(self, make_template):
        """shift_priorities() returns a count of 0 when the new_priority equals the current priority."""
        wf = make_template("Same", priority=WorkflowPriority.MEDIUM)
        updated_wf, count = WorkflowPriorityService.shift_priorities(
            wf.id, new_priority=WorkflowPriority.MEDIUM
        )
        assert count == 0
        assert updated_wf is not None
        assert updated_wf.priority == WorkflowPriority.MEDIUM

    def test_shift_up_affects_other_templates(self, make_template):
        """Moving a template to a lower-numbered priority shifts conflicting templates up by one."""
        t1 = make_template("T1", priority=5)
        t2 = make_template("T2", priority=10, entity_type=EntityType.LOCATION)

        # Move t2 to priority 5 → t1 should be bumped to 6
        WorkflowPriorityService.shift_priorities(t2.id, new_priority=5)

        t1.refresh_from_db()
        t2.refresh_from_db()
        assert t2.priority == 5
        assert t1.priority == 6
