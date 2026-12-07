"""
Tests for UUIDResolver._resolve_uuid's leaf-segment fallback for nested/dotted
field names (VAMSG-1754).

Fully mocked, no-DB: _get_model_class is patched to return a fake model whose
manager resolves any pk to an instance named after the requested model path, so
each test asserts both *which* model the field mapped to and the display value.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from apps.core.services.uuid_resolver import UUIDResolver


def _fake_model_class(model_path):
    model = MagicMock()
    model.objects.get.side_effect = lambda pk: SimpleNamespace(
        name=f"{model_path}:{pk}", filename=f"{model_path}:{pk}"
    )
    return model


@pytest.fixture
def resolver():
    resolver = UUIDResolver()
    with patch.object(resolver, '_get_model_class', side_effect=_fake_model_class) as get_model:
        resolver.get_model = get_model
        yield resolver


def test_nested_field_resolves_via_leaf_segment(resolver):
    value = str(uuid4())

    assert resolver._resolve_uuid('purchase_info.vendor', value) == f"suppliers.Supplier:{value}"
    resolver.get_model.assert_called_once_with('suppliers.Supplier')


def test_multi_dot_path_resolves_via_last_segment(resolver):
    value = str(uuid4())

    assert resolver._resolve_uuid('a.b.vendor', value) == f"suppliers.Supplier:{value}"


def test_leaf_lookup_is_case_insensitive(resolver):
    value = str(uuid4())

    assert resolver._resolve_uuid('Purchase_Info.Vendor', value) == f"suppliers.Supplier:{value}"


def test_unmapped_leaf_returns_none(resolver):
    assert resolver._resolve_uuid('purchase_info.not_a_mapped_field', str(uuid4())) is None
    resolver.get_model.assert_not_called()


def test_unmapped_nested_field_keeps_original_uuid_in_payload(resolver):
    value = str(uuid4())

    assert resolver.resolve_payload({'purchase_info.not_a_mapped_field': value}) == {
        'purchase_info.not_a_mapped_field': value
    }


def test_exact_full_key_match_takes_precedence_over_leaf(resolver):
    resolver.add_field_mapping('purchase_info.vendor', 'users.User', 'name')
    value = str(uuid4())

    assert resolver._resolve_uuid('purchase_info.vendor', value) == f"users.User:{value}"
    resolver.get_model.assert_called_once_with('users.User')


def test_wildcard_suffix_is_stripped_from_leaf(resolver):
    value = str(uuid4())

    assert resolver._resolve_uuid('x.document_ids[*]', value) == f"documents.Document:{value}"


@pytest.mark.parametrize('operator_value_key', ['purchase_info.vendor', 'a.b.vendor'])
def test_in_not_in_list_with_nested_field_resolves_each_uuid(resolver, operator_value_key):
    # IN / NOT_IN conditions store a list of UUIDs; WorkflowConditionSerializer
    # resolves them via resolve_payload({field_name: field_value}) -> _resolve_list.
    first, second = str(uuid4()), str(uuid4())

    resolved = resolver.resolve_payload({operator_value_key: [first, second]})

    assert resolved == {
        operator_value_key: [f"suppliers.Supplier:{first}", f"suppliers.Supplier:{second}"]
    }


def test_in_list_with_unmapped_nested_field_keeps_original_uuids(resolver):
    values = [str(uuid4()), str(uuid4())]

    assert resolver.resolve_payload({'x.unknown': values}) == {'x.unknown': values}
