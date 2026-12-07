"""
WorkflowCondition._normalize_ids(): what save() stores so that the condition
evaluators and the master-data delete guards (references_value_q) see the same
ids. Pure unit tests - no database.

DB-backed behaviour of the guards is in test_master_data_delete_guards.py.
"""
import json
import uuid

from apps.workflows.enums import ConditionOperator
from apps.workflows.models import WorkflowCondition

UPPER = '7F91FDFD-AACF-40D1-8D4A-A6CCE12D9676'
LOWER = '7f91fdfd-aacf-40d1-8d4a-a6cce12d9676'


def _normalized(operator, value, field_value):
    condition = WorkflowCondition(
        field_name='manufacturer', operator=operator, value=value, field_value=field_value
    )
    condition._normalize_ids()
    return condition


class TestUuidCase:
    def test_in_list_uuids_lowercased_in_field_value_and_value(self):
        c = _normalized(ConditionOperator.IN, json.dumps([UPPER]), [UPPER])
        assert c.field_value == [LOWER]
        assert json.loads(c.value) == [LOWER]

    def test_equals_uuid_lowercased(self):
        c = _normalized(ConditionOperator.EQUALS, UPPER, UPPER)
        assert c.value == LOWER
        assert c.field_value == LOWER

    def test_uuid_objects_become_strings(self):
        object_id = uuid.uuid4()
        c = _normalized(ConditionOperator.IN, '', [object_id])
        assert c.field_value == [str(object_id)]

    def test_non_uuid_values_untouched(self):
        # Text / number conditions and non-canonical strings must not be rewritten.
        c = _normalized(ConditionOperator.IN, '[12345, "ABC"]', [12345, 'ABC', 'A' * 32])
        assert c.field_value == [12345, 'ABC', 'A' * 32]
        assert c.value == '[12345, "ABC"]'

    def test_plain_text_value_untouched(self):
        c = _normalized(ConditionOperator.EQUALS, 'Laptop ABC', 'Laptop ABC')
        assert c.value == 'Laptop ABC'
        assert c.field_value == 'Laptop ABC'


class TestListOnlyInValue:
    """An IN / NOT_IN list sent only in `value` (JSON text) must also land in
    field_value, which is what the evaluators and the delete guards read."""

    def test_in_backfills_field_value_from_value(self):
        c = _normalized(ConditionOperator.IN, json.dumps([UPPER, LOWER]), None)
        assert c.field_value == [LOWER, LOWER]

    def test_not_in_backfills_empty_list(self):
        object_id = str(uuid.uuid4())
        c = _normalized(ConditionOperator.NOT_IN, json.dumps([object_id]), [])
        assert c.field_value == [object_id]

    def test_existing_field_value_wins(self):
        kept, ignored = str(uuid.uuid4()), str(uuid.uuid4())
        c = _normalized(ConditionOperator.IN, json.dumps([ignored]), [kept])
        assert c.field_value == [kept]

    def test_single_value_operator_not_backfilled(self):
        c = _normalized(ConditionOperator.EQUALS, json.dumps(['a']), None)
        assert c.field_value is None

    def test_non_json_value_left_alone(self):
        c = _normalized(ConditionOperator.IN, 'not json', None)
        assert c.field_value is None
        assert c.value == 'not json'
