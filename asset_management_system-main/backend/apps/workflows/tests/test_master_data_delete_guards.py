"""
Master-data delete guards vs. workflow conditions (VAMSG-1769, VAMSG-1794).

A master-data record must not be deleted while an active workflow template has
a condition that references it, whatever the operator: EQUALS / NOT_EQUALS
store the id as a scalar, IN / NOT_IN store it inside the field_value array.

DB-backed: real rows in the fixed test tenant database (settings.test). Views
are called directly via APIRequestFactory (not self.client), so the tests do
not depend on TenantMiddleware's JWT org lookup - the same approach as
apps/rfid/tests/test_reader_mobile_list.py.

    python -m pytest apps/workflows/tests/test_master_data_delete_guards.py --ds=settings.test
"""
import json
import uuid
from unittest.mock import patch

import pytest
from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test - run with --ds=settings.test",
        allow_module_level=True,
    )

from apps.assets.manufacturers.models import Manufacturer  # noqa: E402
from apps.assets.manufacturers.views import ManufacturerDetailView  # noqa: E402
from apps.company.models import Company  # noqa: E402
from apps.core.company_context import company_context  # noqa: E402
from apps.master.models import AssetStatus, Model  # noqa: E402
from apps.master.views import AssetStatusViewSet, ModelDetailView  # noqa: E402
from apps.multi_tenancy.testing import TEST_TENANT_ID, TenantAPITestCase  # noqa: E402
from apps.suppliers.models import Supplier  # noqa: E402
from apps.suppliers.views import SupplierDetailView  # noqa: E402
from apps.users.models import User  # noqa: E402
from apps.workflows.enums import (  # noqa: E402
    ConditionOperator as Op,
    EntityType,
    EventType,
    WorkflowPriority,
)
from apps.workflows.models import WorkflowCondition, WorkflowTemplate  # noqa: E402
from apps.workflows.serializers import (  # noqa: E402
    WorkflowConditionSerializer,
    WorkflowTemplateSerializer,
)

ALL_OPERATORS = (Op.EQUALS, Op.NOT_EQUALS, Op.IN, Op.NOT_IN)
LIST_OPERATORS = (Op.IN, Op.NOT_IN)


class ConditionTestCase(TenantAPITestCase):

    def setUp(self):
        super().setUp()
        # Company id doubles as the tenant id, so it must match the registered
        # test tenant database.
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Test Company")
        self._templates = 0

    def template(self):
        self._templates += 1
        return WorkflowTemplate.objects.create(
            name=f"WF-{self._templates}",
            entity_type=EntityType.ASSET,
            event_type=EventType.DELETE,
            priority=WorkflowPriority.MEDIUM,
            company=self.company,
        )

    def condition(self, template, field_name, operator, ids):
        """Store a condition in the shape the UI and template serializer write."""
        ids = [str(i) for i in ids]
        if operator in LIST_OPERATORS:
            value, field_value = json.dumps(ids), ids
        else:
            value = field_value = ids[0]
        return WorkflowCondition.objects.create(
            workflow_template=template,
            field_name=field_name,
            operator=operator,
            value=value,
            field_value=field_value,
        )

    @staticmethod
    def ids_for(operator, target):
        """The target alone for single-value operators; target plus another id for lists."""
        return [uuid.uuid4(), target] if operator in LIST_OPERATORS else [target]


class ReferencingTests(ConditionTestCase):
    """WorkflowCondition.referencing / is_referenced / referencing_template_names."""

    def test_every_operator_is_matched(self):
        for operator in ALL_OPERATORS:
            with self.subTest(operator=operator):
                target = uuid.uuid4()
                template = self.template()
                self.condition(template, "asset_status", operator, self.ids_for(operator, target))

                self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))
                self.assertEqual(
                    WorkflowCondition.referencing_template_names([target], field_names=["asset_status"]),
                    [template.name],
                )

    def test_unrelated_id_is_not_matched(self):
        self.condition(self.template(), "asset_status", Op.IN, [uuid.uuid4(), uuid.uuid4()])
        self.condition(self.template(), "asset_condition", Op.EQUALS, [uuid.uuid4()])

        self.assertFalse(WorkflowCondition.is_referenced(uuid.uuid4(), field_names=["asset_status"]))

    def test_other_field_is_not_matched(self):
        target = uuid.uuid4()
        self.condition(self.template(), "asset_condition", Op.IN, [target])

        self.assertFalse(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_field_name_icontains_matches_derived_fields(self):
        target = uuid.uuid4()
        self.condition(self.template(), "details[*].from_location", Op.NOT_IN, [target])

        self.assertTrue(WorkflowCondition.is_referenced(target, field_name_icontains="location"))

    def test_condition_of_deleted_template_is_ignored(self):
        target = uuid.uuid4()
        template = self.template()
        self.condition(template, "asset_status", Op.IN, [target])
        WorkflowTemplate.objects.filter(id=template.id).update(is_deleted=True)

        self.assertFalse(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_template_names_are_distinct_and_sorted(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        template_b = self.template()  # WF-1
        template_a = self.template()  # WF-2
        self.condition(template_b, "model", Op.IN, [first, second])
        self.condition(template_a, "model", Op.EQUALS, [second])

        self.assertEqual(
            WorkflowCondition.referencing_template_names([first, second], field_names=["model"]),
            sorted([template_a.name, template_b.name]),
        )
        self.assertEqual(WorkflowCondition.referencing_template_names([], field_names=["model"]), [])

    def test_uppercase_uuid_is_normalised_on_save_and_matched(self):
        target = uuid.uuid4()
        condition = WorkflowCondition.objects.create(
            workflow_template=self.template(),
            field_name="asset_status",
            operator=Op.IN,
            value=json.dumps([str(target).upper()]),
            field_value=[str(target).upper()],
        )

        condition.refresh_from_db()
        self.assertEqual(condition.field_value, [str(target)])
        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_list_sent_only_in_value_is_matched(self):
        target = uuid.uuid4()
        WorkflowCondition.objects.create(
            workflow_template=self.template(),
            field_name="asset_status",
            operator=Op.NOT_IN,
            value=json.dumps([str(target)]),
        )

        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_scalar_only_in_field_value_is_matched(self):
        # The evaluators read field_value, so an EQUALS id there must block too.
        target = uuid.uuid4()
        WorkflowCondition.objects.create(
            workflow_template=self.template(),
            field_name="asset_status",
            operator=Op.EQUALS,
            value="",
            field_value=str(target),
        )

        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))


class WritePathTests(ConditionTestCase):
    """The API write paths store IN / NOT_IN ids where the guards look."""

    def _create_template(self, name, condition):
        serializer = WorkflowTemplateSerializer(data={
            "name": name,
            "entity_type": EntityType.ASSET,
            "event_type": EventType.DELETE,
            "priority": WorkflowPriority.MEDIUM,
            "conditions": [condition],
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)
        return serializer.save()

    def test_template_create_with_in_condition(self):
        target = str(uuid.uuid4())
        ids = [str(uuid.uuid4()), target]
        self._create_template("WF-Create-IN", {
            "field_name": "asset_status", "operator": Op.IN,
            "value": json.dumps(ids), "field_value": ids,
        })

        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_template_create_with_list_only_in_value(self):
        target = str(uuid.uuid4())
        template = self._create_template("WF-Create-Value", {
            "field_name": "asset_status", "operator": Op.NOT_IN, "value": [target],
        })

        condition = WorkflowCondition.objects.get(workflow_template=template)
        self.assertEqual(condition.field_value, [target])
        self.assertEqual(json.loads(condition.value), [target])
        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))

    def test_condition_update_from_equals_to_in(self):
        target = uuid.uuid4()
        condition = self.condition(self.template(), "asset_status", Op.EQUALS, [uuid.uuid4()])
        ids = [str(uuid.uuid4()), str(target).upper()]

        serializer = WorkflowConditionSerializer(
            condition, data={"operator": Op.IN, "value": json.dumps(ids), "field_value": ids}, partial=True
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()

        self.assertTrue(WorkflowCondition.is_referenced(target, field_names=["asset_status"]))


@patch.object(AssetStatusViewSet, "permission_classes", [AllowAny])
@patch.object(ModelDetailView, "permission_classes", [AllowAny])
@patch.object(ManufacturerDetailView, "permission_classes", [AllowAny])
@patch.object(SupplierDetailView, "permission_classes", [AllowAny])
class DeleteGuardApiTests(ConditionTestCase):
    """End-to-end: the DELETE endpoints return 400 and change nothing while referenced."""

    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(
            email="delete-guard@example.com",
            password="testpassword",
            first_name="Delete",
            last_name="Guard",
        )

    def _delete(self, view, **kwargs):
        request = APIRequestFactory().delete("/")
        force_authenticate(request, user=self.user)
        with company_context(str(self.company.id)):
            return view(request, **kwargs)

    def delete_status(self, asset_status):
        return self._delete(AssetStatusViewSet.as_view({"delete": "destroy"}), status_id=asset_status.id)

    def delete_supplier(self, supplier):
        return self._delete(SupplierDetailView.as_view(), supplierId=supplier.id)

    def delete_model(self, model):
        return self._delete(ModelDetailView.as_view(), pk=model.id)

    def delete_manufacturer(self, manufacturer):
        return self._delete(ManufacturerDetailView.as_view(), pk=manufacturer.id)

    def manufacturer(self, name):
        return Manufacturer.objects.create(name=name, company=self.company)

    # --- Asset Status (VAMSG-1769) ---------------------------------------------

    def test_asset_status_delete_blocked_for_every_operator(self):
        for operator in ALL_OPERATORS:
            with self.subTest(operator=operator):
                asset_status = AssetStatus.objects.create(name=f"Status {operator}", company=self.company)
                self.condition(self.template(), "asset_status", operator, self.ids_for(operator, asset_status.id))

                response = self.delete_status(asset_status)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
                self.assertIn("workflow conditions", response.data["error"])
                self.assertTrue(AssetStatus.objects.filter(id=asset_status.id).exists())

    def test_asset_status_delete_allowed_when_not_referenced(self):
        asset_status = AssetStatus.objects.create(name="Status free", company=self.company)
        self.condition(self.template(), "asset_status", Op.IN, [uuid.uuid4(), uuid.uuid4()])

        response = self.delete_status(asset_status)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None))
        self.assertFalse(AssetStatus.objects.filter(id=asset_status.id).exists())

    def test_asset_status_delete_allowed_when_template_deleted(self):
        asset_status = AssetStatus.objects.create(name="Status old template", company=self.company)
        template = self.template()
        self.condition(template, "asset_status", Op.IN, [asset_status.id])
        WorkflowTemplate.objects.filter(id=template.id).update(is_deleted=True)

        response = self.delete_status(asset_status)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None))

    # --- Supplier ----------------------------------------------------------------

    def test_supplier_delete_blocked_for_nested_vendor_fields(self):
        # Asset supplier fields are nested, so conditions store the dotted path.
        cases = [
            ("purchase_info.vendor", Op.IN),
            ("warranties[*].warranty_vendor", Op.NOT_IN),
            ("warranties[*].amc_vendor", Op.EQUALS),
        ]
        for field_name, operator in cases:
            with self.subTest(field_name=field_name):
                supplier = Supplier.objects.create(name=f"Sup {field_name}", company=self.company)
                template = self.template()
                condition = self.condition(template, field_name, operator, self.ids_for(operator, supplier.id))

                response = self.delete_supplier(supplier)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
                self.assertIn(template.name, response.data["detail"])
                self.assertTrue(Supplier.objects.filter(id=supplier.id).exists())
                self.assertTrue(WorkflowCondition.objects.filter(id=condition.id).exists())

    def test_supplier_delete_allowed_when_not_referenced(self):
        supplier = Supplier.objects.create(name="Sup free", company=self.company)
        self.condition(self.template(), "purchase_info.vendor", Op.IN, [uuid.uuid4()])

        response = self.delete_supplier(supplier)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None))
        self.assertFalse(Supplier.objects.filter(id=supplier.id).exists())

    # --- Model -------------------------------------------------------------------

    def test_model_delete_blocked_and_condition_kept(self):
        for operator in (Op.EQUALS, Op.IN):
            with self.subTest(operator=operator):
                model = Model.objects.create(name=f"Model {operator}", manufacturer=self.manufacturer(f"Mfr {operator}"))
                template = self.template()
                condition = self.condition(template, "model", operator, self.ids_for(operator, model.id))

                response = self.delete_model(model)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
                self.assertIn(template.name, response.data["detail"])
                self.assertTrue(Model.objects.filter(id=model.id).exists())
                # Previously an EQUALS condition was deleted here, leaving a template
                # with no conditions that then matched every event.
                self.assertTrue(WorkflowCondition.objects.filter(id=condition.id).exists())

    # --- Manufacturer ------------------------------------------------------------

    def test_manufacturer_delete_blocked_by_in_condition(self):
        manufacturer = self.manufacturer("Mfr IN")
        template = self.template()
        self.condition(template, "manufacturer", Op.IN, [manufacturer.id, uuid.uuid4()])

        response = self.delete_manufacturer(manufacturer)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn(template.name, response.data["detail"])
        self.assertTrue(Manufacturer.objects.filter(id=manufacturer.id).exists())

    def test_manufacturer_delete_blocked_when_its_model_is_referenced(self):
        manufacturer = self.manufacturer("Mfr via model")
        model = Model.objects.create(name="Model via mfr", manufacturer=manufacturer)
        template = self.template()
        self.condition(template, "model", Op.NOT_IN, [model.id])

        response = self.delete_manufacturer(manufacturer)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn(template.name, response.data["detail"])
        self.assertTrue(Manufacturer.objects.filter(id=manufacturer.id).exists())
        # The cascade to the models must not have run.
        self.assertTrue(Model.objects.filter(id=model.id).exists())

    def test_manufacturer_delete_allowed_when_not_referenced(self):
        manufacturer = self.manufacturer("Mfr free")
        model = Model.objects.create(name="Model free", manufacturer=manufacturer)
        self.condition(self.template(), "manufacturer", Op.IN, [uuid.uuid4()])

        response = self.delete_manufacturer(manufacturer)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None))
        self.assertFalse(Manufacturer.objects.filter(id=manufacturer.id).exists())
        self.assertFalse(Model.objects.filter(id=model.id).exists())
