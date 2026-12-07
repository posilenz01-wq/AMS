"""
Service for handling workflow templates.
"""

import logging
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils.translation import gettext_lazy as _

from apps.workflows.enums import ConditionOperator
from apps.workflows.models import WorkflowTemplate
from apps.core.permissions.role_access import has_admin_role_access

logger = logging.getLogger(__name__)

_SENTINEL = object()  # Unique marker to distinguish "not found" from None value

class WorkflowTemplateService:
    """
    Service for handling workflow templates.
    """

    @classmethod
    def _search_nested_value(cls, data, field_path, *, return_all=False):
        """
        Recursively search for a field in nested JSON objects and arrays.

        Supports both simple field names and dot-notation paths.

        Args:
            data       : The data structure to search (dict, list, or primitive)
            field_path : Field name (e.g. "status") or dot-notation path (e.g. "user.address.city")
                        Use wildcards for list traversal: "orders[*].status"
            return_all : If True, return all matches as a list.
                        If False (default), return the first match.

        Returns:
            - Single mode  (return_all=False): value if found, _SENTINEL if not found
            - Multiple mode (return_all=True) : list of all matched values (empty = not found)

        Usage:
            result = cls._search_nested_value(data, "city")
            if result is _SENTINEL:
                # field truly missing
            else:
                # result is the actual value (could be None)

            results = cls._search_nested_value(data, "user.address.city")
            results = cls._search_nested_value(data, "orders[*].status", return_all=True)
        """
        results = []
        cls._search_recursive(data, field_path, results, seen=set(), return_all=return_all)

        if return_all:
            return results
        return results[0] if results else _SENTINEL


    @classmethod
    def _search_recursive(cls, data, field_path, results, seen, return_all):
        """Internal recursive worker."""

        # ── Circular reference guard ──────────────────────────────────────────
        try:
            data_id = id(data)
            if data_id in seen:
                return
            if isinstance(data, (dict, list)):
                seen = seen | {data_id}   # copy-on-write: child branches don't pollute siblings
        except Exception:
            return

        # ── Dot-notation / wildcard path resolution ───────────────────────────
        if "." in field_path or "[*]" in field_path:
            cls._resolve_path(data, field_path, results, seen, return_all)
            return

        # ── Simple field name: search current level + recurse ─────────────────
        if isinstance(data, dict):
            if field_path in data:
                results.append(data[field_path])
                if not return_all:
                    return  # early exit after first match

            if return_all or not results:  # skip deep search once found in single mode
                for value in data.values():
                    if not return_all and results:
                        break
                    cls._search_recursive(value, field_path, results, seen, return_all)

        elif isinstance(data, list):
            for item in data:
                if not return_all and results:
                    break
                cls._search_recursive(item, field_path, results, seen, return_all)


    @classmethod
    def _resolve_path(cls, data, field_path, results, seen, return_all):
        """
        Resolve a dot-notation or wildcard path against data.

        Supported syntax:
            "a.b.c"         → nested dict keys
            "a[*].b"        → expand list at 'a', then get 'b' from each item
        """
        # Split on first segment
        # e.g. "user.address.city" → ("user", "address.city")
        #      "orders[*].status"  → ("orders[*]", "status")
        parts = field_path.split(".", 1)
        head = parts[0]
        tail = parts[1] if len(parts) > 1 else None

        # Wildcard list expansion: "orders[*]"
        if head.endswith("[*]"):
            key = head[:-3]
            collection = data.get(key) if isinstance(data, dict) else None
            if isinstance(collection, list):
                for item in collection:
                    if not return_all and results:
                        break
                    if tail:
                        cls._resolve_path(item, tail, results, seen, return_all)
                    else:
                        results.append(item)
            return

        # Regular key traversal
        if isinstance(data, dict) and head in data:
            next_data = data[head]
            if tail:
                cls._resolve_path(next_data, tail, results, seen, return_all)
            else:
                results.append(next_data)

        elif isinstance(data, list):
            # Auto-expand lists when traversing a path
            for item in data:
                if not return_all and results:
                    break
                cls._resolve_path(item, field_path, results, seen, return_all)

    @classmethod
    def find_matching_templates(cls, entity_type, event_type, user, form_data):
        """
        Find matching workflow templates based on entity type, event type, and form data.
        
        Args:
            entity_type: The type of entity (e.g., 'location', 'asset', 'asset_transfer')
            event_type: The type of event (e.g., 'create', 'update', 'delete')
            user: The user to check role assignments for (required)
            form_data: The form data to evaluate conditions against
            
        Returns:
            list: A list of matching workflow templates
        """
        try:
            # Build filter criteria
            filter_criteria = {
                'entity_type': entity_type,
                'event_type': event_type,
            }
            
            # Find templates matching criteria
            templates = WorkflowTemplate.objects.filter(
                **filter_criteria
            ).prefetch_related('conditions', 'role_assignments', 'approval_levels').order_by('created_at')
            
            if not templates.exists():
                return []
            
            matching_templates = []
            unconditional_templates = []
            
            # Evaluate conditions for each template
            for template in templates:
                # Check if template has at least one approval level
                if not template.approval_levels.exists():   # type: ignore[attr-defined]
                    continue

                # check if template has at least one role assignment
                if not template.role_assignments.exists():   # type: ignore[attr-defined]
                    continue

                # Track unconditional templates (no conditions) as fallback candidates.
                if not template.conditions.exists():         # type: ignore[attr-defined]
                    unconditional_templates.append({
                        'id': template.id,
                        'name': template.name,
                        'description': template.description,
                        'priority': template.priority,
                        'conditions_count': 0,
                        'created_at': template.created_at,
                    })
                    continue

                # Check if user has required role assignments for the template
                # Below code need to re-visit :: bug
                if not has_admin_role_access(user):
                    role_assignments = template.role_assignments.all()  # type: ignore[attr-defined]
                    if role_assignments.exists():
                        user_has_role = False
                        for role_assignment in role_assignments:
                            if user.has_role(role_assignment.role):
                                user_has_role = True
                                break
                        if not user_has_role:
                            continue

                conditions = template.conditions.all()      # type: ignore[attr-defined]
                
                # Disabling the below logic for now. Please refer to requirement before enabling it again.
                # # If there are no conditions, this template is a match
                # if not conditions.exists():
                #     matching_templates.append({
                #         'id': template.id,
                #         'name': template.name,
                #         'description': template.description,
                #         'priority': template.priority
                #     })
                #     continue
                
                # Check if all conditions are met
                all_conditions_met = True
                
                for condition in conditions:
                    field_name = condition.field_name
                    operator = condition.operator
                    # expected_value = condition.value      # Deprecated
                    expected_value = condition.field_value

                    # # Get the actual value from form data
                    # # First try direct lookup. Only fall back to nested search
                    # # when the field is actually absent from the top-level data.

                    if "[*]" in field_name:
                        result = cls._search_nested_value(form_data, field_name, return_all=True)
                    else:
                        result = cls._search_nested_value(form_data, field_name)
                        
                    if result is _SENTINEL:
                        all_conditions_met = False
                        break

                    logger.debug(f"Evaluating condition for template '{template.name}': field '{field_name}' with operator '{operator}' against expected value '{expected_value}' and actual value '{result}'")

                    # If path contained [*], result is a list → evaluate each item against the operator
                    if "[*]" in field_name and isinstance(result, list):
                        if not cls._evaluate_list_condition(result, operator, expected_value):
                            all_conditions_met = False
                            break
                    elif not cls._evaluate_condition(result, operator, expected_value):
                        all_conditions_met = False
                        break
                
                if all_conditions_met:
                    matching_templates.append({
                        'id': template.id,
                        'name': template.name,
                        'description': template.description,
                        'priority': template.priority,
                        'conditions_count': conditions.count(),
                        'created_at': template.created_at
                    })

            # If conditional templates matched, prefer the most specific one.
            if len(matching_templates) > 1:
                # Secondary sort by conditions_count then select the first template.
                matching_templates.sort(key=lambda x: (x['conditions_count'], x['created_at']), reverse=True)
                matching_templates = [matching_templates[0]]

            if matching_templates:
                return matching_templates

            # Fallback: if no conditional match exists, trigger the unconditional template.
            if unconditional_templates:
                unconditional_templates.sort(key=lambda x: (x['priority'], x['created_at']), reverse=True)
                return [unconditional_templates[0]]

            return []
        
        except Exception as e:
            logger.error(f"Error finding matching templates: {str(e)}")
            return []
    
    
    @classmethod
    def _evaluate_condition(cls, actual_value, operator, expected_value):
        """
        Evaluate a condition based on operator.
        
        Args:
            actual_value: The actual value from form data [string, number, boolean, list]
            operator: The operator to use for comparison
            expected_value: The expected value to compare against [string, number, boolean, list]
            
        Returns:
            bool: True if the condition is met, False otherwise
        """

        def _coerce(actual, expected):
            """Try to cast actual_value to the type of expected_value. Returns (coerced, success)."""
            if actual is None or expected is None:
                return actual, True
            try:
                return type(expected)(actual), True
            except (ValueError, TypeError):
                return actual, False

        def _safe_compare(actual, expected, comparator):
            """Attempt comparison after coercion; return False on type mismatch."""
            # When the condition value is a stored numeric type, use Decimal to avoid
            # int truncation: e.g. _coerce(100.5, 100) → int(100.5) = 100, so
            # 100.5 > 100 would wrongly return False.
            if isinstance(expected, (int, float)):
                from decimal import Decimal, InvalidOperation
                try:
                    return comparator(Decimal(str(actual)), Decimal(str(expected)))
                except (InvalidOperation, TypeError, ValueError, AttributeError):
                    pass
            coerced, ok = _coerce(actual, expected)
            if not ok:
                return False
            try:
                return comparator(coerced, expected)
            except TypeError:
                return False

        def _to_str(value):
            return value if isinstance(value, str) else str(value) if value is not None else ""

        if operator == ConditionOperator.EQUALS:
            coerced, ok = _coerce(actual_value, expected_value)
            return ok and coerced == expected_value

        elif operator == ConditionOperator.NOT_EQUALS:
            coerced, ok = _coerce(actual_value, expected_value)
            return (not ok) or coerced != expected_value

        elif operator == ConditionOperator.GREATER_THAN:
            return _safe_compare(actual_value, expected_value, lambda a, e: a > e)

        elif operator == ConditionOperator.LESS_THAN:
            return _safe_compare(actual_value, expected_value, lambda a, e: a < e)

        elif operator == ConditionOperator.GREATER_THAN_OR_EQUALS:
            return _safe_compare(actual_value, expected_value, lambda a, e: a >= e)

        elif operator == ConditionOperator.LESS_THAN_OR_EQUALS:
            return _safe_compare(actual_value, expected_value, lambda a, e: a <= e)

        elif operator == ConditionOperator.CONTAINS:
            # actual_value (string/list) contains expected_value
            try:
                return expected_value in actual_value
            except TypeError:
                try:
                    return str(expected_value) in _to_str(actual_value)
                except TypeError:
                    return False

        elif operator == ConditionOperator.NOT_CONTAINS:
            try:
                return expected_value not in actual_value
            except TypeError:
                try:
                    return str(expected_value) not in _to_str(actual_value)
                except TypeError:
                    return False

        elif operator == ConditionOperator.STARTS_WITH:
            return _to_str(actual_value).startswith(_to_str(expected_value))

        elif operator == ConditionOperator.ENDS_WITH:
            return _to_str(actual_value).endswith(_to_str(expected_value))

        elif operator == ConditionOperator.IN:
            # If actual_value is a list (e.g. MULTI_DROPDOWN/MULTI_CHOICES), use
            # intersection semantics: pass if at least one entity value appears in
            # the expected criteria list. This mirrors MultiDropdownService logic.
            if isinstance(actual_value, list):
                criteria = (
                    [str(v) for v in expected_value]
                    if isinstance(expected_value, list)
                    else [str(expected_value)]
                )
                return any(str(v) in criteria for v in actual_value)
            # Scalar path: actual_value is a member of expected_value (a collection)
            try:
                return actual_value in expected_value
            except TypeError:
                try:
                    coerced, _ = _coerce(actual_value, next(iter(expected_value), None))
                    return coerced in expected_value
                except (TypeError, StopIteration):
                    return False

        elif operator == ConditionOperator.NOT_IN:
            # If actual_value is a list (e.g. MULTI_DROPDOWN/MULTI_CHOICES), use
            # intersection semantics: pass if none of the entity values appear in
            # the expected criteria list.
            if isinstance(actual_value, list):
                criteria = (
                    [str(v) for v in expected_value]
                    if isinstance(expected_value, list)
                    else [str(expected_value)]
                )
                return all(str(v) not in criteria for v in actual_value)
            try:
                return actual_value not in expected_value
            except TypeError:
                try:
                    coerced, _ = _coerce(actual_value, next(iter(expected_value), None))
                    return coerced not in expected_value
                except (TypeError, StopIteration):
                    return False

        elif operator == ConditionOperator.BETWEEN:
            # expected_value should be [min, max] (inclusive)
            try:
                low, high = expected_value[0], expected_value[1]
                return _safe_compare(actual_value, low, lambda a, e: a >= e) and \
                    _safe_compare(actual_value, high, lambda a, e: a <= e)
            except (TypeError, IndexError, KeyError):
                return False

        elif operator == ConditionOperator.NOT_BETWEEN:
            try:
                low, high = expected_value[0], expected_value[1]
                return not (
                    _safe_compare(actual_value, low, lambda a, e: a >= e) and
                    _safe_compare(actual_value, high, lambda a, e: a <= e)
                )
            except (TypeError, IndexError, KeyError):
                return False

        elif operator == ConditionOperator.IS_NULL:
            return actual_value is None

        elif operator == ConditionOperator.IS_NOT_NULL:
            return actual_value is not None

        elif operator == ConditionOperator.IS_EMPTY:
            if actual_value is None:
                return True
            try:
                return len(actual_value) == 0
            except TypeError:
                return False  # Non-None, non-sized types (int, float, bool) are not empty

        elif operator == ConditionOperator.IS_NOT_EMPTY:
            if actual_value is None:
                return False
            try:
                return len(actual_value) > 0
            except TypeError:
                return True  # Non-None, non-sized types are considered non-empty

        return False
    
    @classmethod  
    def _evaluate_list_condition(cls, actual_list, operator, expected_value, match="any"):
        """
        Evaluate a scalar operator against a list actual_value.

        Args:
            actual_list   : list of values from form data  e.g. ["alice@x.com", "bob@x.com"]
            operator      : scalar operator                e.g. ConditionOperator.CONTAINS
            expected_value: value to compare against       e.g. "@x.com"
            match         : "any" → True if at least one item matches  (default)
                            "all" → True if every item matches

        Returns:
            bool
        """
        if not actual_list:
            return False

        results = (
            cls._evaluate_condition(item, operator, expected_value)
            for item in actual_list
        )

        return any(results) if match == "any" else all(results)
