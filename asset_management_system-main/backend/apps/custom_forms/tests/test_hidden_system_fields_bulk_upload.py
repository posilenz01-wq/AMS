"""
VAMSG-1796: system fields disabled in Custom Forms › Standard Fields
(SystemFieldVisibility.is_hidden=True) must not appear in the bulk-upload
templates, must not be imported from an uploaded (stale) xlsx template and must
not be offered as workflow fields. A field still used by a workflow cannot be
disabled; workflows that already use a hidden field are reported, not changed.

Mock-based: DB-backed tests cannot run locally (TenantNotAvailableError).
"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from openpyxl import Workbook
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.assets.categories.models import AssetCategory
from apps.assets.disposals.models import AssetDisposalRequest
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.assets.models import Asset
from apps.assets.purchase_info.models import AssetPurchaseInfo
from apps.assets.transfers.models import AssetTransferRequest
from apps.assets.warranties.models import AssetWarranty
from apps.audits.models import AuditRequest
from apps.bulk_uploads.enums import BUFieldType, BulkFieldConfig
from apps.bulk_uploads.tasks import _new_parse_local_file
from apps.core.utils.model_mapper import BUModelFieldMapper, ModelFieldMapper
from apps.custom_forms.serializers import SystemFieldVisibilitySerializer
from apps.master.models import Location
from apps.workflows.enums import EntityType
from apps.workflows.models import WorkflowCondition
from apps.workflows.services.field_service import FieldService


HIDDEN_ASSET = {"serial_number", "purchase_info.invoice_number", "warranties[*].amc_vendor"}


def _cfg(name, group=None, field_type=BUFieldType.TEXT, label=None):
    return BulkFieldConfig(field_name=name, field_type=field_type, group=group, header_label=label)


# ---------------------------------------------------------------------------
# CustomFieldModelMixin helpers
# ---------------------------------------------------------------------------

class TestGetHiddenSystemFieldSlugs:

    def test_queries_hidden_non_mandatory_rows_for_the_model(self):
        ct = object()
        qs = MagicMock()
        qs.values_list.return_value = ["description", "purchase_info.invoice_number"]
        with patch("apps.custom_forms.mixins.ContentType.objects.get_for_model", return_value=ct) as get_ct, \
                patch("apps.custom_forms.models.SystemFieldVisibility.objects") as sfv_objects:
            sfv_objects.filter.return_value = qs
            result = Asset.get_hidden_system_field_slugs()

        get_ct.assert_called_once_with(Asset)
        sfv_objects.filter.assert_called_once_with(content_type=ct, is_hidden=True, is_mandatory=False)
        qs.values_list.assert_called_once_with("slug", flat=True)
        assert result == {"description", "purchase_info.invoice_number"}


class TestExcludeHiddenSystemFields:

    def test_adds_only_top_level_hidden_fields(self):
        with patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET):
            result = Asset.exclude_hidden_system_fields(["is_disposed"])

        assert result == ["is_disposed", "serial_number"]

    def test_reuses_hidden_slugs_passed_in(self):
        with patch.object(Asset, "get_hidden_system_field_slugs") as fetch:
            result = Asset.exclude_hidden_system_fields([], {"serial_number"})

        fetch.assert_not_called()
        assert result == ["serial_number"]

    def test_no_duplicates_with_static_exclusions(self):
        with patch.object(Location, "get_hidden_system_field_slugs", return_value={"address", "latitude"}):
            result = Location.exclude_hidden_system_fields(["location_hierarchy", "address"])

        assert result == ["location_hierarchy", "address", "latitude"]

    def test_no_hidden_fields_returns_static_list(self):
        with patch.object(AssetCategory, "get_hidden_system_field_slugs", return_value=set()):
            result = AssetCategory.exclude_hidden_system_fields(["category_hierarchy"])

        assert result == ["category_hierarchy"]


# ---------------------------------------------------------------------------
# get_bu_field_exclusions(): static list + the model's own hidden fields
# ---------------------------------------------------------------------------

class TestBuFieldExclusions:

    def test_asset_excludes_its_top_level_hidden_fields(self):
        with patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET):
            result = Asset.get_bu_field_exclusions()

        assert "is_disposed" in result
        assert "serial_number" in result
        # nested ones are dropped by Asset.get_bu_nested_field_mappings(), not here
        assert "purchase_info.invoice_number" not in result

    def test_nested_models_keep_their_static_list_and_do_not_depend_on_asset(self):
        with patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET) as fetch:
            assert AssetPurchaseInfo.get_bu_field_exclusions() == []
            assert AssetWarranty.get_bu_field_exclusions() == []
            assert AssetFinancialInfo.get_bu_field_exclusions() == []

        fetch.assert_not_called()

    def test_location(self):
        with patch.object(Location, "get_hidden_system_field_slugs", return_value={"description", "latitude", "longitude"}):
            result = Location.get_bu_field_exclusions()

        assert result == ["location_hierarchy", "address", "description", "latitude", "longitude"]

    def test_asset_category(self):
        with patch.object(AssetCategory, "get_hidden_system_field_slugs", return_value={"description"}):
            result = AssetCategory.get_bu_field_exclusions()

        assert result == ["category_hierarchy", "description"]


# ---------------------------------------------------------------------------
# get_bu_field_mappings(), end to end through the real BUModelFieldMapper
# (only the DB lookups are mocked)
# ---------------------------------------------------------------------------

class TestEntityBuFieldMappings:

    def _mapping_keys(self, model, hidden):
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(model, "get_hidden_system_field_slugs", return_value=hidden):
            return set(model.get_bu_field_mappings())

    def test_asset_drops_hidden_top_level_and_nested_fields(self):
        visible = self._mapping_keys(Asset, set())
        result = self._mapping_keys(Asset, HIDDEN_ASSET)

        assert HIDDEN_ASSET <= visible
        assert visible - result == HIDDEN_ASSET

    def test_asset_fetches_hidden_slugs_once_per_call(self):
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET) as fetch:
            Asset.get_bu_field_mappings()

        fetch.assert_called_once_with()

    def test_empty_hidden_slugs_gives_the_unfiltered_mapping(self):
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET) as fetch:
            result = set(Asset.get_bu_field_mappings(hidden_slugs=set()))

        fetch.assert_not_called()
        assert HIDDEN_ASSET <= result

    def test_location_drops_hidden_fields(self):
        hidden = {"description", "latitude", "longitude"}
        visible = self._mapping_keys(Location, set())
        result = self._mapping_keys(Location, hidden)

        assert hidden <= visible
        assert visible - result == hidden

    def test_asset_category_drops_hidden_fields(self):
        visible = self._mapping_keys(AssetCategory, set())
        result = self._mapping_keys(AssetCategory, {"description"})

        assert "description" in visible
        assert visible - result == {"description"}

    def test_exclusions_are_read_once_per_model(self):
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Location, "get_bu_field_exclusions", return_value=["location_hierarchy", "address"]) as excl:
            Location.get_bu_field_mappings()

        excl.assert_called_once_with()


# ---------------------------------------------------------------------------
# Workflow fields: hidden system fields are not offered / accepted
# ---------------------------------------------------------------------------

class TestWorkflowFieldMappings:

    def _mapping_keys(self, model, hidden):
        with patch.object(ModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(model, "get_hidden_system_field_slugs", return_value=hidden):
            return set(model.get_workflow_field_mappings())

    def test_asset_drops_hidden_top_level_and_nested_fields(self):
        visible = self._mapping_keys(Asset, set())
        result = self._mapping_keys(Asset, HIDDEN_ASSET)

        assert HIDDEN_ASSET <= visible
        assert visible - result == HIDDEN_ASSET

    def test_asset_fetches_hidden_slugs_once_per_call(self):
        with patch.object(ModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET) as fetch:
            Asset.get_workflow_field_mappings()

        fetch.assert_called_once_with()

    @pytest.mark.parametrize("model, hidden_field", [
        (Location, "latitude"),
        (AssetCategory, "default_depreciation_rate"),
        (AssetTransferRequest, "comments"),
        (AssetDisposalRequest, "permit"),
    ])
    def test_drops_hidden_fields(self, model, hidden_field):
        visible = self._mapping_keys(model, set())
        result = self._mapping_keys(model, {hidden_field})

        assert hidden_field in visible
        assert visible - result == {hidden_field}

    def test_exclusions_are_read_once_per_model(self):
        with patch.object(ModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Location, "get_workflow_field_exclusions", return_value=[]) as excl:
            Location.get_workflow_field_mappings()

        excl.assert_called_once_with()

    def test_condition_on_hidden_field_is_rejected(self):
        # Stand-in instead of a model instance: assigning the FK goes through the tenant DB router.
        condition = SimpleNamespace(
            workflow_template=SimpleNamespace(entity_type=EntityType.ASSET),
            field_name="purchase_info.invoice_number",
        )
        with patch.object(ModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Asset, "get_hidden_system_field_slugs", return_value=HIDDEN_ASSET):
            with pytest.raises(DjangoValidationError) as exc:
                WorkflowCondition.clean(condition)

        assert "field_name" in exc.value.message_dict


# ---------------------------------------------------------------------------
# Disabling a field that a workflow still uses is blocked
# ---------------------------------------------------------------------------

class TestGetTemplatesUsingField:

    def test_returns_sorted_unique_template_names_for_the_entity(self):
        with patch("apps.workflows.models.WorkflowTemplate.objects") as objects:
            objects.filter.return_value.filter.return_value.values_list.return_value = ["B", "A", "B"]
            result = FieldService.get_templates_using_field(Asset, "serial_number")

        objects.filter.assert_called_once_with(entity_type__in=[EntityType.ASSET], is_deleted=False)
        objects.filter.return_value.filter.return_value.values_list.assert_called_once_with("name", flat=True)
        assert result == ["A", "B"]

    def test_model_without_workflows_returns_empty(self):
        with patch("apps.workflows.models.WorkflowTemplate.objects") as objects:
            assert FieldService.get_templates_using_field(AuditRequest, "title") == []

        objects.filter.assert_not_called()


class TestBlockHidingFieldInUse:

    def _validate(self, attrs, is_hidden=False, is_mandatory=False, slug="serial_number"):
        # Stand-in for the SystemFieldVisibility row (a model instance would need the tenant DB router).
        instance = SimpleNamespace(
            slug=slug,
            is_hidden=is_hidden,
            is_mandatory=is_mandatory,
            content_type=SimpleNamespace(model_class=lambda: Asset),
        )
        return SystemFieldVisibilitySerializer(instance).validate(attrs)

    def test_hiding_a_field_used_by_workflows_is_blocked(self):
        with patch.object(FieldService, "get_templates_using_field", return_value=["Asset approval", "High value"]) as used:
            with pytest.raises(DRFValidationError) as exc:
                self._validate({"is_hidden": True})

        used.assert_called_once_with(Asset, "serial_number")
        assert "Asset approval, High value" in str(exc.value.detail["is_hidden"])

    def test_hiding_an_unused_field_is_allowed(self):
        with patch.object(FieldService, "get_templates_using_field", return_value=[]):
            assert self._validate({"is_hidden": True}) == {"is_hidden": True}

    def test_no_lookup_when_showing_or_already_hidden(self):
        with patch.object(FieldService, "get_templates_using_field") as used:
            self._validate({"is_hidden": False})
            self._validate({"is_hidden": True}, is_hidden=True)

        used.assert_not_called()

    def test_mandatory_field_still_cannot_be_hidden(self):
        with patch.object(FieldService, "get_templates_using_field") as used:
            with pytest.raises(DRFValidationError) as exc:
                self._validate({"is_hidden": True}, is_mandatory=True)

        used.assert_not_called()
        assert "mandatory" in str(exc.value.detail["is_hidden"])


# ---------------------------------------------------------------------------
# Workflows that already use a field hidden before the block existed: report only
# ---------------------------------------------------------------------------

class _WorkflowOnlyModel:
    """A workflow entity that is not in Custom Forms (e.g. User): never checked."""


class TestReportWorkflowsUsingHiddenFields:

    @staticmethod
    def _template(name="Asset approval", pk=1):
        return {"workflow_template": SimpleNamespace(name=name), "workflow_template_id": pk}

    def _run(self, mapping, conditions=(), levels=()):
        from apps.custom_forms.services.system_field_service import report_workflows_using_hidden_system_fields

        with patch.object(FieldService, "ENTITY_CLASS_MAPPING", mapping), \
                patch("apps.workflows.models.WorkflowCondition.objects") as condition_objects, \
                patch("apps.workflows.models.ApprovalLevel.objects") as level_objects:
            condition_objects.filter.return_value.select_related.return_value = list(conditions)
            level_objects.filter.return_value.select_related.return_value = list(levels)
            result = report_workflows_using_hidden_system_fields()
        return result, condition_objects, level_objects

    def test_reports_conditions_level_conditions_and_modifiable_fields(self):
        hidden = {"serial_number", "purchase_info.invoice_number"}
        condition = SimpleNamespace(field_name="serial_number", **self._template())
        level = SimpleNamespace(
            id=7,
            conditional_field="purchase_info.invoice_number",
            modifiable_fields=["asset_name", "serial_number"],
            **self._template(),
        )

        with patch.object(Asset, "get_hidden_system_field_slugs", return_value=hidden):
            result, condition_objects, level_objects = self._run(
                {EntityType.ASSET: Asset}, conditions=[condition], levels=[level]
            )

        condition_objects.filter.assert_called_once_with(
            field_name__in=hidden,
            workflow_template__entity_type=EntityType.ASSET,
            workflow_template__is_deleted=False,
        )
        assert result["errors"] == []
        assert result["to_review"] == [
            "Workflow template 'Asset approval' (1): condition on hidden field 'serial_number'",
            "Workflow template 'Asset approval' (1): approval level 7 conditional on hidden field "
            "'purchase_info.invoice_number'",
            "Workflow template 'Asset approval' (1): approval level 7 lets approvers modify hidden field(s) "
            "serial_number",
        ]

    def test_read_only(self):
        level = SimpleNamespace(id=7, conditional_field=None, modifiable_fields=["serial_number"], **self._template())

        with patch.object(Asset, "get_hidden_system_field_slugs", return_value={"serial_number"}):
            _, condition_objects, level_objects = self._run({EntityType.ASSET: Asset}, levels=[level])

        for objects in (condition_objects, level_objects):
            for name in ("update", "delete", "bulk_update", "create"):
                getattr(objects, name).assert_not_called()
                getattr(objects.filter.return_value, name).assert_not_called()
        assert level.modifiable_fields == ["serial_number"]

    def test_no_query_when_nothing_hidden_or_model_not_in_custom_forms(self):
        with patch.object(Location, "get_hidden_system_field_slugs", return_value=set()):
            result, condition_objects, level_objects = self._run(
                {EntityType.LOCATION: Location, EntityType.USER: _WorkflowOnlyModel}
            )

        condition_objects.filter.assert_not_called()
        level_objects.filter.assert_not_called()
        assert result == {"to_review": [], "errors": []}

    def test_error_for_one_model_does_not_stop_the_others(self):
        condition = SimpleNamespace(field_name="latitude", **self._template("Location approval", 2))

        with patch.object(Asset, "get_hidden_system_field_slugs", side_effect=RuntimeError("boom")), \
                patch.object(Location, "get_hidden_system_field_slugs", return_value={"latitude"}):
            result, _, _ = self._run(
                {EntityType.ASSET: Asset, EntityType.LOCATION: Location}, conditions=[condition]
            )

        assert result["errors"] == ["Could not check workflows for hidden Asset fields: boom"]
        assert result["to_review"] == [
            "Workflow template 'Location approval' (2): condition on hidden field 'latitude'"
        ]


# ---------------------------------------------------------------------------
# Parser: a stale xlsx template must not import hidden-field columns
# ---------------------------------------------------------------------------

def _write_xlsx(path, headers, row):
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    ws.append(row)
    wb.save(path)
    return str(path)


class _FakeModelWithoutCustomForms:
    @classmethod
    def get_bu_field_mappings(cls):
        return {"name": _cfg("name", label="Name")}


class TestParserDropsHiddenColumns:
    """Real Asset mapping; only the DB lookups are mocked."""

    # Headers of a template downloaded while nothing was hidden.
    HEADERS = ["Asset Name", "Serial Number", "Purchase_Info Invoice Number", "Warranties[*] Amc Vendor"]
    ROW = ["Laptop", "SN-1", "INV-1", "Acme"]

    def _parse(self, tmp_path, hidden):
        path = _write_xlsx(tmp_path / "old.xlsx", self.HEADERS, self.ROW)
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}), \
                patch.object(Asset, "get_hidden_system_field_slugs", return_value=hidden):
            return _new_parse_local_file(path, Asset)

    def test_headers_match_the_template(self):
        with patch.object(BUModelFieldMapper, "get_entity_cf_field_mapping", return_value={}):
            full = Asset.get_bu_field_mappings(hidden_slugs=set())

        keys = ["asset_name", "serial_number", "purchase_info.invoice_number", "warranties[*].amc_vendor"]
        assert [full[k].excel_header for k in keys] == self.HEADERS

    def test_columns_kept_when_fields_are_visible(self, tmp_path):
        records = self._parse(tmp_path, set())

        assert records == [{
            "asset_name": "Laptop",
            "serial_number": "SN-1",
            "purchase_info": {"invoice_number": "INV-1"},
            "warranties[*]": {"amc_vendor": "Acme"},
        }]

    def test_multi_word_hidden_column_is_dropped(self, tmp_path):
        records = self._parse(tmp_path, {"serial_number"})

        assert "serial number" not in records[0]
        assert "serial_number" not in records[0]
        assert records[0]["asset_name"] == "Laptop"

    def test_nested_hidden_columns_are_dropped(self, tmp_path):
        records = self._parse(tmp_path, {"purchase_info.invoice_number", "warranties[*].amc_vendor"})

        assert records == [{"asset_name": "Laptop", "serial_number": "SN-1"}]

    def test_model_without_custom_forms_is_unchanged(self, tmp_path):
        path = _write_xlsx(tmp_path / "dept.xlsx", ["Name", "Description"], ["Ops", "kept"])
        records = _new_parse_local_file(path, _FakeModelWithoutCustomForms)

        assert records == [{"name": "Ops", "description": "kept"}]
