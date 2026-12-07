"""
Centralised report serializers for the generic report framework.

These are full copies of the original report serializers scattered across
apps/assets/, apps/audits/, and apps/schedule/, extended with:

  - ``custom_fields``        — raw ``{slug: value}`` dict as stored in DB.
  - ``custom_fields_detail`` — enriched representation (CHOICES resolved to
                               ``{id, label}``, MULTI_CHOICES to ``[{id, label}]``).

The original serializers in their source apps are left untouched so that the
service-layer code and legacy API endpoints continue to work unchanged.

Custom-field columns in the grid schema use the dot-path key pattern
``"custom_fields_detail.<slug>"``.  The ``ReportDataMapper`` in
``apps/reporting/services/data_mapper.py`` resolves these paths when
projecting serialised rows into export-ready flat arrays.

Serializer names follow the convention ``Report<Entity><Concept>Serializer``:

  Report Asset    Live        → ReportAssetLiveSerializer
  Report Asset    Tagging     → ReportAssetTaggingSerializer
  Report Asset    Valuation   → ReportAssetValuationSerializer
  Report Asset    Utilization → ReportAssetUtilizationSerializer
  Report Asset    Transfer    → ReportAssetTransferSerializer
  Report Asset    Disposal    → ReportAssetDisposalSerializer
  Report Audit    Asset       → ReportAuditAssetSerializer
  Report Audit    Request     → ReportAuditRequestSerializer
  Report Activity Cost        → ReportActivityCostSerializer
  Report Activity SLA         → ReportActivitySLASerializer
  Report Asset    Location Mismatch → ReportAssetLocationMismatchSerializer
"""
from __future__ import annotations

from datetime import date

from django.utils import timezone
from rest_framework import serializers

from apps.assets.depreciations.services.calculation_service import calculate_net_book_value
from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail
from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferRequest, AssetTransferRequestDetail
from apps.audits.models import AuditAsset, AuditRequest
from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.rfid.models import MovementSession
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin
from apps.custom_forms.services.cf_payload import expand_custom_fields_for_read
from apps.schedule.models import Activity
from apps.users.serializers import UserDropDownSerializer
from apps.workflows.models_transaction import ApprovalStatus


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_asset_custom_fields(asset: Asset | None) -> dict:
    """Return the raw custom_fields dict for an asset, guarding against None."""
    if asset is None:
        return {}
    return asset.custom_fields or {}


def _expand_asset_custom_fields(asset: Asset | None) -> dict:
    """Return the enriched custom_fields_detail for an asset, guarding against None."""
    return expand_custom_fields_for_read(Asset, _get_asset_custom_fields(asset))


def _expand_model_custom_fields(model_class, obj) -> dict:
    """Return enriched custom_fields_detail for any model instance with a custom_fields JSONField."""
    if obj is None:
        return {}
    return expand_custom_fields_for_read(model_class, obj.custom_fields or {})


def _user_detail(user) -> dict | None:
    """Return {id, name, email} dict matching UserDropDownSerializer shape."""
    if user is None:
        return None
    name = f"{user.first_name} {user.last_name}".strip() or user.username
    return {"id": str(user.id), "name": name, "email": user.email}


def _get_latest_workflow_approval(workflow_instance):
    """Return (user_detail, completed_date) for the latest APPROVED workflow task.

    Uses ``prefetched_approved_tasks`` when available (set by the queryset
    Prefetch) to avoid an extra DB hit per report row.
    """
    if workflow_instance is None:
        return None, None

    if hasattr(workflow_instance, 'prefetched_approved_tasks'):
        tasks = workflow_instance.prefetched_approved_tasks
        latest_task = tasks[0] if tasks else None
    else:
        latest_task = (
            workflow_instance.approval_tasks
            .filter(status=ApprovalStatus.APPROVED, completed_by__isnull=False)
            .select_related('completed_by')
            .order_by('-completed_date')
            .first()
        )

    if latest_task is None:
        return None, None

    return _user_detail(latest_task.completed_by), latest_task.completed_date


# ===========================================================================
# 1. Asset Live Report
# ===========================================================================

class ReportAssetLiveSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Live Report — FK fields follow AssetSerializer _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    department_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    parent_asset_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    asset_status_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    manufacturer_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    model_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    assigned_to_detail = UserDropDownSerializer(source="assigned_to", read_only=True)
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d")
    # UDF: FK expansion — not stored as JSON in DB
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)

    # custom_fields and custom_fields_detail are injected automatically by
    # CustomFieldDataSerializerMixin.to_representation — no explicit declaration needed.

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "description",
            "asset_category_detail",
            "department_detail",
            "location_detail",
            "parent_asset_detail",
            "asset_status_detail",
            "manufacturer_detail",
            "model_detail",
            "assigned_to_detail",
            "created_at",
            "created_by_detail",
        ]

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_department_detail(self, obj):
        if obj.department:
            return {"id": str(obj.department.id), "name": obj.department.name}
        return None

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type or None,
                "location_hierarchy": obj.location.location_hierarchy or None,
            }
        return None

    def get_parent_asset_detail(self, obj):
        if obj.parent_asset:
            return {
                "id": str(obj.parent_asset.id),
                "asset_tag": obj.parent_asset.asset_tag,
                "asset_name": obj.parent_asset.asset_name,
            }
        return None

    def get_asset_status_detail(self, obj):
        if obj.asset_status:
            return {"id": str(obj.asset_status.id), "name": obj.asset_status.name}
        return None

    def get_manufacturer_detail(self, obj):
        if obj.manufacturer:
            return {"id": str(obj.manufacturer.id), "name": obj.manufacturer.name}
        return None

    def get_model_detail(self, obj):
        if obj.model:
            return {"id": str(obj.model.id), "name": obj.model.name}
        return None


# ===========================================================================
# 2. Asset Tagging Report
# ===========================================================================

class ReportAssetTaggingSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Tagging Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    rfid_epc_id = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d")
    # UDF: FK expansion — not stored as JSON in DB
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)

    # custom_fields and custom_fields_detail are injected automatically by
    # CustomFieldDataSerializerMixin.to_representation — no explicit declaration needed.

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "description",
            "asset_category_detail",
            "location_detail",
            "rfid_epc_id",
            "created_at",
            "created_by_detail",
        ]

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type or None,
                "location_hierarchy": obj.location.location_hierarchy or None,
            }
        return None


# ===========================================================================
# 3. Asset Valuation Report
# ===========================================================================

class ReportAssetValuationSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Valuation Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    serial_number = serializers.CharField(read_only=True)
    purchase_value = serializers.DecimalField(max_digits=20, decimal_places=2, read_only=True)
    current_value = serializers.DecimalField(max_digits=20, decimal_places=2, read_only=True)
    purchase_date = serializers.DateField(read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    # UDF: calculated by NBV depreciation service — not stored in DB
    asset_valuation = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d")
    updated_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d")
    # UDF: FK expansion — not stored as JSON in DB
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)

    # custom_fields and custom_fields_detail are injected automatically by
    # CustomFieldDataSerializerMixin.to_representation — no explicit declaration needed.

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "description",
            "serial_number",
            "purchase_value",
            "current_value",
            "purchase_date",
            "asset_category_detail",
            "location_detail",
            "asset_valuation",
            "created_at",
            "updated_at",
            "created_by_detail",
        ]

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type or None,
                "location_hierarchy": obj.location.location_hierarchy or None,
            }
        return None

    def get_asset_valuation(self, obj):
        as_of_date = date.today()
        try:
            value = round(
                float(
                    calculate_net_book_value(
                        asset_id=obj.id,
                        as_of_date=as_of_date,
                    ).get("netBookValue") or 0
                ),
                2,
            )
        except Exception:
            value = 0.0
        return value


# ===========================================================================
# 4. Asset Utilization Report
# ===========================================================================

class ReportAssetUtilizationSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Utilization Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    department_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True, format="%Y-%m-%d")
    # UDF: calculated from asset status history — not stored in DB
    utilization_percentage = serializers.SerializerMethodField()

    # custom_fields and custom_fields_detail are injected automatically by
    # CustomFieldDataSerializerMixin.to_representation — no explicit declaration needed.

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "description",
            "asset_category_detail",
            "department_detail",
            "location_detail",
            "created_at",
            "utilization_percentage",
        ]

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_department_detail(self, obj):
        if obj.department:
            return {"id": str(obj.department.id), "name": obj.department.name}
        return None

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type or None,
                "location_hierarchy": obj.location.location_hierarchy or None,
            }
        return None

    def get_utilization_percentage(self, obj):
        today = timezone.now().date()
        creation_date = obj.created_at.date()
        total_days = (today - creation_date).days + 1
        if total_days <= 0:
            return 0

        utilized_days = 0
        history_records = obj.history.select_related("asset_status").all().order_by("history_date")

        last_status = None
        last_status_date = None

        for record in history_records:
            record_date = record.history_date.date()
            if record_date < creation_date:
                continue
            if last_status and last_status_date:
                days_in_status = (record_date - last_status_date).days
                if last_status.include_in_utilization:
                    utilized_days += days_in_status
            last_status = record.asset_status
            last_status_date = record_date

        if last_status and last_status_date:
            days_in_last_status = (today - last_status_date).days + 1
            if last_status.include_in_utilization:
                utilized_days += days_in_last_status

        return round((utilized_days / total_days) * 100, 2)


# ===========================================================================
# 5. Asset Transfer Report
# ===========================================================================

class ReportAssetTransferSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Transfer Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # FK traversal: asset.asset_tag — not a column on AssetTransferRequestDetail
    asset_tag = serializers.CharField(source="asset.asset_tag", read_only=True)
    # FK traversal: asset.asset_name — not a column on AssetTransferRequestDetail
    asset_name = serializers.CharField(source="asset.asset_name", read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    requestor_detail = serializers.SerializerMethodField()
    # FK traversal + DB alias: transfer_request.created_at → report column key 'request_date'
    request_date = serializers.DateTimeField(
        source="transfer_request.created_at", format="%Y-%m-%d", read_only=True
    )
    # UDF: FK expansion — not stored as JSON in DB
    source_location_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    source_custodian_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    source_department_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    destination_location_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    destination_custodian_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    destination_department_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    asset_status_detail = serializers.SerializerMethodField()
    # FK traversal: transfer_request.comments — not a column on AssetTransferRequestDetail
    comments = serializers.CharField(source="transfer_request.comments", read_only=True)
    # FK traversal: transfer_request.reason display value — not a column on AssetTransferRequestDetail
    transfer_reason = serializers.SerializerMethodField()
    # FK traversal: transfer_request.status display value — not a column on AssetTransferRequestDetail
    transfer_status = serializers.SerializerMethodField()
    # UDF: last workflow approver for the transfer request
    approver_detail = serializers.SerializerMethodField()
    # UDF: date when the transfer request was approved
    approved_on = serializers.SerializerMethodField()

    # UDF: custom_fields sourced from related Asset — not a column on this model's table
    custom_fields = serializers.SerializerMethodField()
    # UDF: custom_fields_detail sourced from related Asset — not a column on this model's table
    custom_fields_detail = serializers.SerializerMethodField()
    # UDF: custom_fields from AssetTransferRequest — exposed under transfer_request_detail namespace
    transfer_request_detail = serializers.SerializerMethodField()

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "asset_category_detail",
            "requestor_detail",
            "request_date",
            "source_location_detail",
            "source_custodian_detail",
            "source_department_detail",
            "destination_location_detail",
            "destination_custodian_detail",
            "destination_department_detail",
            "asset_status_detail",
            "comments",
            "transfer_reason",
            "transfer_status",
            "approver_detail",
            "approved_on",
            "custom_fields",
            "custom_fields_detail",
            "transfer_request_detail",
        ]

    def get_asset_category_detail(self, obj):
        cat = obj.asset.asset_category if obj.asset else None
        if cat:
            return {"id": str(cat.id), "name": cat.name}
        return None

    def get_requestor_detail(self, obj):
        user = obj.transfer_request.created_by if obj.transfer_request else None
        return _user_detail(user)

    def get_source_location_detail(self, obj):
        if obj.from_location:
            return {
                "id": str(obj.from_location.id), 
                "name": obj.from_location.name,
                "location_hierarchy": obj.from_location.location_hierarchy,
            }
        return None

    def get_source_custodian_detail(self, obj):
        return _user_detail(obj.current_custodian)

    def get_source_department_detail(self, obj):
        if obj.current_department:
            return {"id": str(obj.current_department.id), "name": obj.current_department.name}
        return None

    def get_destination_location_detail(self, obj):
        loc = obj.transfer_request.to_location if obj.transfer_request else None
        if loc:
            return {
                "id": str(loc.id), 
                "name": loc.name,
                "location_hierarchy": loc.location_hierarchy,
            }
        return None

    def get_destination_custodian_detail(self, obj):
        user = obj.transfer_request.target_custodian if obj.transfer_request else None
        return _user_detail(user)

    def get_destination_department_detail(self, obj):
        dept = obj.transfer_request.target_department if obj.transfer_request else None
        if dept:
            return {"id": str(dept.id), "name": dept.name}
        return None

    def get_asset_status_detail(self, obj):
        status = obj.asset.asset_status if obj.asset else None
        if status:
            return {"id": str(status.id), "name": status.name}
        return None

    def get_transfer_reason(self, obj):
        req = obj.transfer_request if obj.transfer_request else None
        if req is None:
            return None
        return req.get_reason_display()

    def get_transfer_status(self, obj):
        req = obj.transfer_request if obj.transfer_request else None
        if req is None:
            return None
        return req.get_status_display()

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj.asset if obj.asset else None)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj.asset if obj.asset else None)

    def get_transfer_request_detail(self, obj):
        req = obj.transfer_request if obj.transfer_request else None
        return {
            "custom_fields_detail": _expand_model_custom_fields(AssetTransferRequest, req),
        }

    def get_approver_detail(self, obj):
        # Transfer no longer has a checkout_approved_by field (removed from
        # AssetTransferRequest); when no workflow is defined the request is approved implicitly
        # (status change only) and null is correct.
        request = obj.transfer_request if obj.transfer_request else None
        user_detail, _ = _get_latest_workflow_approval(request.workflow_instance if request else None)
        return user_detail

    def get_approved_on(self, obj):
        # Transfer no longer has a checkout_approved_at field; null is correct when no workflow.
        request = obj.transfer_request if obj.transfer_request else None
        _, approved_on = _get_latest_workflow_approval(request.workflow_instance if request else None)
        return approved_on.date().isoformat() if approved_on else None


# ===========================================================================
# 6. Asset Disposal Report
# ===========================================================================

class ReportAssetDisposalSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Disposal Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # FK traversal: asset.asset_tag — not a column on AssetDisposalRequestDetail
    asset_tag = serializers.CharField(source="asset.asset_tag", read_only=True)
    # FK traversal: asset.asset_name — not a column on AssetDisposalRequestDetail
    asset_name = serializers.CharField(source="asset.asset_name", read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    department_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    disposal_requestor_detail = serializers.SerializerMethodField()
    # UDF: last workflow approver for the disposal request
    approver_detail = serializers.SerializerMethodField()
    # UDF: date when the disposal request was approved
    approved_on = serializers.SerializerMethodField()
    # FK traversal: asset.purchase_value — not a column on AssetDisposalRequestDetail
    purchase_value = serializers.DecimalField(
        source="asset.purchase_value", max_digits=15, decimal_places=2, read_only=True
    )
    sold_value = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    # DB alias: 'calculated_depreciation_value' → report column key 'accumulative_depreciation_value'
    accumulative_depreciation_value = serializers.DecimalField(
        source="calculated_depreciation_value", max_digits=15, decimal_places=2, read_only=True
    )
    # UDF: calculated_depreciation_value − sold_value — not stored in DB
    difference = serializers.SerializerMethodField()
    # DB alias: 'disposal_date' → report column key 'date_of_disposal'
    date_of_disposal = serializers.DateField(source="disposal_date", read_only=True)
    comments = serializers.CharField(read_only=True)

    # UDF: custom_fields sourced from related Asset — not a column on this model's table
    custom_fields = serializers.SerializerMethodField()
    # UDF: custom_fields_detail sourced from related Asset — not a column on this model's table
    custom_fields_detail = serializers.SerializerMethodField()
    # UDF: custom_fields from AssetDisposalRequest — exposed under asset_disposal_request_detail namespace
    asset_disposal_request_detail = serializers.SerializerMethodField()

    class Meta:
        model = AssetDisposalRequestDetail
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "asset_category_detail",
            "location_detail",
            "department_detail",
            "disposal_requestor_detail",
            "approver_detail",
            "approved_on",
            "purchase_value",
            "sold_value",
            "accumulative_depreciation_value",
            "difference",
            "date_of_disposal",
            "comments",
            "custom_fields",
            "custom_fields_detail",
            "asset_disposal_request_detail",
        ]

    def get_asset_category_detail(self, obj):
        cat = obj.asset.asset_category if obj.asset else None
        if cat:
            return {"id": str(cat.id), "name": cat.name}
        return None

    def get_location_detail(self, obj):
        loc = obj.asset.location if obj.asset else None
        if loc:
            return {
                "id": str(loc.id), 
                "name": loc.name,
                "location_hierarchy": loc.location_hierarchy,
            }
        return None

    def get_department_detail(self, obj):
        dept = obj.asset.department if obj.asset else None
        if dept:
            return {"id": str(dept.id), "name": dept.name}
        return None

    def get_disposal_requestor_detail(self, obj):
        user = obj.asset_disposal_request.created_by if obj.asset_disposal_request else None
        return _user_detail(user)

    def get_approver_detail(self, obj):
        # Disposal has no checkout_approved_by field; when no workflow is defined
        # the request is approved implicitly (status change only) and null is correct.
        request = obj.asset_disposal_request if obj.asset_disposal_request else None
        user_detail, _ = _get_latest_workflow_approval(request.workflow_instance if request else None)
        return user_detail

    def get_approved_on(self, obj):
        # Disposal has no checkout_approved_at field; null is correct when no workflow.
        request = obj.asset_disposal_request if obj.asset_disposal_request else None
        _, approved_on = _get_latest_workflow_approval(request.workflow_instance if request else None)
        return approved_on.date().isoformat() if approved_on else None

    def get_difference(self, obj):
        if obj.calculated_depreciation_value is not None and obj.sold_value is not None:
            return obj.calculated_depreciation_value - obj.sold_value
        return None

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj.asset if obj.asset else None)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj.asset if obj.asset else None)

    def get_asset_disposal_request_detail(self, obj):
        req = obj.asset_disposal_request if obj.asset_disposal_request else None
        return {
            "custom_fields_detail": _expand_model_custom_fields(AssetDisposalRequest, req),
        }


# ===========================================================================
# 7. Audit Asset Report
# ===========================================================================

class ReportAuditAssetSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Audit Asset Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # UDF: FK traversal audit_request.id — not a column on AuditAsset
    audit_id = serializers.SerializerMethodField()
    # UDF: FK traversal audit_request.name — not a column on AuditAsset
    audit_name = serializers.SerializerMethodField()
    # UDF: FK traversal audit_request.audit_type (choice display) — not a column on AuditAsset
    audit_type = serializers.SerializerMethodField()
    # UDF: FK expansion (reverified_by or verified_by) — not stored as JSON in DB
    audited_by_detail = serializers.SerializerMethodField()
    # UDF: reverified_at or verified_at — not a single DB column
    audited_date = serializers.SerializerMethodField()
    # UDF: FK traversal asset.asset_tag — not a column on AuditAsset
    asset_code = serializers.SerializerMethodField()
    # UDF: FK traversal asset.asset_name — not a column on AuditAsset
    asset_name = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    asset_category_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    # UDF: resolved from status choices + is_extra_asset flag — not stored as a single DB column
    outcome = serializers.SerializerMethodField()
    # UDF: reverification_remarks or remarks — not a single DB column
    remarks = serializers.SerializerMethodField()

    # UDF: custom_fields sourced from related Asset — not a column on this model's table
    custom_fields = serializers.SerializerMethodField()
    # UDF: custom_fields_detail sourced from related Asset — not a column on this model's table
    custom_fields_detail = serializers.SerializerMethodField()
    # UDF: maps raw AuditAssetStatus choice value to frontend-friendly label
    status = serializers.SerializerMethodField()
    is_extra_asset = serializers.BooleanField()

    class Meta:
        model = AuditAsset
        fields = [
            "sno",
            "audit_id",
            "audit_name",
            "audit_type",
            "audited_by_detail",
            "audited_date",
            "asset_code",
            "asset_name",
            "asset_category_detail",
            "location_detail",
            "outcome",
            "remarks",
            "custom_fields",
            "custom_fields_detail",
            "status",
            "is_extra_asset",
        ]

    def get_audit_id(self, obj):
        return str(obj.audit_request.id)

    def get_audit_name(self, obj):
        return obj.audit_request.name

    def get_audit_type(self, obj):
        return dict(
            obj.audit_request._meta.get_field("audit_type").choices
        ).get(obj.audit_request.audit_type, obj.audit_request.audit_type)

    def get_audited_by_detail(self, obj):
        user = obj.reverified_by or obj.verified_by
        return _user_detail(user)

    def get_audited_date(self, obj):
        if obj.reverified_at:
            return obj.reverified_at.isoformat()
        if obj.verified_at:
            return obj.verified_at.isoformat()
        return None

    def get_asset_code(self, obj):
        return obj.asset.asset_tag if obj.asset else None

    def get_asset_name(self, obj):
        return obj.asset.asset_name if obj.asset else None

    def get_asset_category_detail(self, obj):
        cat = obj.asset.asset_category if obj.asset else None
        if cat:
            return {"id": str(cat.id), "name": cat.name}
        return None

    def get_location_detail(self, obj):
        loc = obj.asset.location if obj.asset else None
        if loc:
            return {"id": str(loc.id), "name": loc.name}
        return None

    def get_outcome(self, obj):
        from apps.audits.models import AuditAssetStatus
        if obj.is_extra_asset:
            return "Extra Asset"
        return dict(AuditAssetStatus.choices).get(obj.status, "No Action")

    def get_remarks(self, obj):
        return obj.reverification_remarks or obj.remarks or ""

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj.asset if obj.asset else None)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj.asset if obj.asset else None)

    def get_status(self, obj):
        status_mapping = {
            "no_action": "pending",
            "present": "present",
            "not_present": "not_present",
            "invalid": "invalid",
            "extra": "extra",
        }
        return status_mapping.get(obj.status, obj.status)


# ===========================================================================
# 7v1. Audit Asset Report v1 — Asset-centric; shows audited + non-audited
# ===========================================================================

class ReportAuditAssetV1Serializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Asset-centric audit report — includes never-audited assets with null audit fields."""

    sno                   = serializers.IntegerField(read_only=True)
    asset_code            = serializers.SerializerMethodField()
    asset_category_detail = serializers.SerializerMethodField()
    location_detail       = serializers.SerializerMethodField()
    audit_name            = serializers.SerializerMethodField()
    audit_type            = serializers.SerializerMethodField()
    audited_by_detail     = serializers.SerializerMethodField()
    audited_date          = serializers.SerializerMethodField()
    outcome               = serializers.SerializerMethodField()
    remarks               = serializers.SerializerMethodField()
    custom_fields         = serializers.SerializerMethodField()
    custom_fields_detail  = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = [
            "sno", "asset_code", "asset_name",
            "asset_category_detail", "location_detail",
            "audit_name", "audit_type",
            "audited_by_detail", "audited_date",
            "outcome", "remarks",
            "custom_fields", "custom_fields_detail",
        ]

    def _get_last_audit(self, obj):
        instances = getattr(obj, "prefetched_audit_instances", [])
        return instances[0] if instances else None

    def get_asset_code(self, obj):
        return obj.asset_tag

    def get_asset_category_detail(self, obj):
        cat = obj.asset_category
        return {"id": str(cat.id), "name": cat.name} if cat else None

    def get_location_detail(self, obj):
        loc = obj.location
        return {"id": str(loc.id), "name": loc.name} if loc else None

    def get_audit_name(self, obj):
        aa = self._get_last_audit(obj)
        return aa.audit_request.name if aa else None

    def get_audit_type(self, obj):
        aa = self._get_last_audit(obj)
        if not aa:
            return None
        return dict(
            aa.audit_request._meta.get_field("audit_type").choices
        ).get(aa.audit_request.audit_type, aa.audit_request.audit_type)

    def get_audited_by_detail(self, obj):
        aa = self._get_last_audit(obj)
        return _user_detail(aa.reverified_by or aa.verified_by) if aa else None

    def get_audited_date(self, obj):
        aa = self._get_last_audit(obj)
        if not aa:
            return None
        ts = aa.reverified_at or aa.verified_at
        return ts.isoformat() if ts else None

    def get_outcome(self, obj):
        from apps.audits.models import AuditAssetStatus
        aa = self._get_last_audit(obj)
        if not aa:
            return "Not Audited"
        if aa.is_extra_asset:
            return "Extra Asset"
        return dict(AuditAssetStatus.choices).get(aa.status, "No Action")

    def get_remarks(self, obj):
        aa = self._get_last_audit(obj)
        return (aa.reverification_remarks or aa.remarks or "") if aa else ""

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj)


# ===========================================================================
# 8. Audit Request Report
# ===========================================================================

class ReportAuditRequestSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Audit Request Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # UDF: str(obj.id) — UUID serialised to string
    audit_id = serializers.SerializerMethodField()
    audit_name = serializers.SerializerMethodField()
    # UDF: choice display value for audit_type — not stored as label in DB
    audit_type = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    audit_user_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    reverifier_detail = serializers.SerializerMethodField()
    # UDF: choice display value for status — not stored as label in DB
    outcome = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = AuditRequest
        fields = [
            "sno",
            "audit_id",
            "audit_name",
            "audit_type",
            "audit_user_detail",
            "reverifier_detail",
            "outcome",
            "start_date",
            "end_date",
            "created_by_detail",
            "created_at",
        ]

    def get_audit_id(self, obj):
        return str(obj.id)

    def get_audit_name(self, obj):
        return obj.name

    def get_audit_type(self, obj):
        return dict(obj._meta.get_field("audit_type").choices).get(
            obj.audit_type, obj.audit_type
        )

    def get_audit_user_detail(self, obj):
        return _user_detail(obj.assigned_auditor)

    def get_reverifier_detail(self, obj):
        return _user_detail(obj.re_verifier)

    def get_outcome(self, obj):
        return dict(obj._meta.get_field("status").choices).get(obj.status, obj.status)

    def get_start_date(self, obj):
        return obj.start_date.isoformat() if obj.start_date else None

    def get_end_date(self, obj):
        return obj.end_date.isoformat() if obj.end_date else None

    def get_created_at(self, obj):
        return obj.created_at.isoformat() if obj.created_at else None


# ===========================================================================
# 9. Activity Cost Report
# ===========================================================================

class ReportActivityCostSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Activity Cost Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # UDF: FK traversal schedule.id — not a column on Activity
    schedule_id = serializers.SerializerMethodField()
    # UDF: FK traversal schedule.name — not a column on Activity
    schedule_name = serializers.SerializerMethodField()
    # DB alias: PK 'id' → report column key 'activity_id'
    activity_id = serializers.UUIDField(source="id", read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    activity_type_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    asset_detail = serializers.SerializerMethodField()
    # DB alias: 'completion_date' → report column key 'date_of_completion'
    date_of_completion = serializers.DateTimeField(
        source="completion_date", format="%Y-%m-%d", read_only=True
    )
    # UDF: aggregated from ActivityCost records — not stored in DB
    total_cost = serializers.FloatField(read_only=True)

    # UDF: custom_fields sourced from related Asset — not a column on this model's table
    custom_fields = serializers.SerializerMethodField()
    # UDF: custom_fields_detail sourced from related Asset — not a column on this model's table
    custom_fields_detail = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = (
            "sno",
            "schedule_id",
            "schedule_name",
            "activity_id",
            "activity_type_detail",
            "asset_detail",
            "date_of_completion",
            "total_cost",
            "custom_fields",
            "custom_fields_detail",
        )

    def get_schedule_id(self, obj):
        return str(obj.schedule.id) if obj.schedule else "N/A"

    def get_schedule_name(self, obj):
        if obj.is_one_off:
            return "One-Off Activity"
        return obj.schedule.name if obj.schedule else "N/A"

    def get_activity_type_detail(self, obj):
        if obj.activity_type:
            return {"id": str(obj.activity_type.id), "name": obj.activity_type.name}
        return None

    def get_asset_detail(self, obj):
        if obj.asset:
            return {
                "id": str(obj.asset.id),
                "asset_tag": obj.asset.asset_tag,
                "asset_name": obj.asset.asset_name,
            }
        return None

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj.asset)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj.asset)


# ===========================================================================
# 10v1. Asset Location Mismatch Report
# ===========================================================================

class ReportAssetLocationMismatchSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Asset Location Mismatch Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    # UDF: FK expansion of the asset's expected location — not stored as JSON in DB
    location_detail = serializers.SerializerMethodField()
    # UDF: correlated subquery annotation (latest RFIDTransaction reader for this asset's EPC) — not a DB column
    # Commented out for now — uncomment together with the `scanned_reader_id`
    # annotation in reports.py's _asset_location_mismatch_queryset if this
    # column needs to come back.
    # scanned_reader_id = serializers.CharField(read_only=True, allow_null=True)
    # UDF: FK expansion of the asset's last-scanned location — not stored as JSON in DB
    last_scanned_location_detail = serializers.SerializerMethodField()
    last_scanned_at = serializers.DateTimeField(read_only=True)

    # custom_fields and custom_fields_detail are injected automatically by
    # CustomFieldDataSerializerMixin.to_representation — no explicit declaration needed.

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "location_detail",
            # "scanned_reader_id",
            "last_scanned_location_detail",
            "last_scanned_at",
        ]

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type or None,
                "location_hierarchy": obj.location.location_hierarchy or None,
            }
        return None

    def get_last_scanned_location_detail(self, obj):
        if obj.last_scanned_location:
            return {
                "id": str(obj.last_scanned_location.id),
                "name": obj.last_scanned_location.name,
                "location_type": obj.last_scanned_location.location_type or None,
                "location_hierarchy": obj.last_scanned_location.location_hierarchy or None,
            }
        return None


# ===========================================================================
# 10. Activity SLA Compliance Report
# ===========================================================================

class ReportActivitySLASerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """Report serializer for Activity SLA Compliance Report — FK fields follow _detail pattern."""

    # UDF: serial number annotated in queryset — not a DB column
    sno = serializers.IntegerField(read_only=True)
    # UDF: FK traversal schedule.id — not a column on Activity
    schedule_id = serializers.SerializerMethodField()
    # UDF: FK traversal schedule.name — not a column on Activity
    schedule_name = serializers.SerializerMethodField()
    # DB alias: PK 'id' → report column key 'activity_id'
    activity_id = serializers.UUIDField(source="id", read_only=True)
    # UDF: FK expansion — not stored as JSON in DB
    asset_detail = serializers.SerializerMethodField()
    # UDF: FK expansion — not stored as JSON in DB
    activity_type_detail = serializers.SerializerMethodField()
    due_date = serializers.SerializerMethodField()
    # UDF: formatted completion_date — same DB column, formatted for display
    executed_on = serializers.SerializerMethodField()
    # UDF: compliance check (completion_date ≤ due_date) — not stored in DB
    sla_compliance = serializers.SerializerMethodField()

    # UDF: custom_fields sourced from related Asset — not a column on this model's table
    custom_fields = serializers.SerializerMethodField()
    # UDF: custom_fields_detail sourced from related Asset — not a column on this model's table
    custom_fields_detail = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = (
            "sno",
            "schedule_id",
            "schedule_name",
            "activity_id",
            "asset_detail",
            "activity_type_detail",
            "due_date",
            "executed_on",
            "sla_compliance",
            "custom_fields",
            "custom_fields_detail",
        )

    def get_schedule_id(self, obj):
        return str(obj.schedule.id) if obj.schedule else "N/A"

    def get_schedule_name(self, obj):
        if obj.schedule:
            return obj.schedule.name
        if obj.is_one_off:
            return "One-Off Activity"
        return "N/A"

    def get_asset_detail(self, obj):
        if obj.asset:
            return {
                "id": str(obj.asset.id),
                "asset_tag": obj.asset.asset_tag,
                "asset_name": obj.asset.asset_name,
            }
        return None

    def get_activity_type_detail(self, obj):
        if obj.activity_type:
            return {"id": str(obj.activity_type.id), "name": obj.activity_type.name}
        return None

    def get_due_date(self, obj):
        return obj.due_date.strftime("%Y-%m-%d") if obj.due_date else "N/A"

    def get_executed_on(self, obj):
        return obj.completion_date.strftime("%Y-%m-%d") if obj.completion_date else "N/A"

    def get_sla_compliance(self, obj):
        is_compliant = (
            obj.status == "COMPLETED"
            and obj.completion_date is not None
            and obj.due_date is not None
            and obj.completion_date.date() <= obj.due_date
        )
        return "Yes" if is_compliant else "No"

    def get_custom_fields(self, obj):
        return _get_asset_custom_fields(obj.asset)

    def get_custom_fields_detail(self, obj):
        return _expand_asset_custom_fields(obj.asset)


# ===========================================================================
# 12. Reader-wise Asset Report - Entry and Exit
# ===========================================================================

class _ReaderLocationDetailSerializer(serializers.Serializer):
    """Reader.location, nested inside reader_detail (a FK-of-a-FK)."""
    location_hierarchy = serializers.CharField(read_only=True)


class _ReaderDetailSerializer(serializers.Serializer):
    """Reader FK, sourced straight off ``obj.reader`` — no UDF needed."""
    device_id = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    location_detail = _ReaderLocationDetailSerializer(source="location", read_only=True)


class _VehicleDetailSerializer(serializers.Serializer):
    """Vehicle FK, sourced straight off ``obj.vehicle``."""
    name = serializers.CharField(read_only=True)
    epc_id = serializers.CharField(read_only=True)


class ReportReaderWiseAssetSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Report serializer for the Reader-wise Asset Report. Root queryset (see
    ``apps.table_config.configs.reports._reader_wise_asset_report_queryset``)
    returns real ``MovementSession`` instances — a plain ``ModelSerializer``
    over real FK objects, not a dict-flattening ``Serializer``, since there's
    no ``.union()`` forcing ``.values()`` here anymore. ``reader_detail`` and
    ``vehicle_detail`` are nested serializers sourced directly off the FK
    (``source="reader"`` / ``source="vehicle"``), not SerializerMethodFields —
    DRF resolves those with no Python-side row logic at all. ``asset_detail``
    is the one field that stays a SerializerMethodField: it combines
    ``asset.asset_tag`` with ``transaction.epc_id`` (the tag actually
    scanned, not necessarily the asset's own registered EPC), and no single
    ``source=`` path can express two different related objects at once.
    """

    reader_detail = _ReaderDetailSerializer(source="reader", read_only=True)
    scanned_at = serializers.DateTimeField(read_only=True)
    # Django's own get_FOO_display(), generated from Reader.reader_type's choices — not a UDF.
    reader_type_label = serializers.CharField(source="reader.get_reader_type_display", read_only=True)
    # Annotated in the queryset (Case/When on movement_type) — a real attribute, not a UDF.
    vehicle_tracking = serializers.BooleanField(read_only=True)
    vehicle_detail = _VehicleDetailSerializer(source="vehicle", read_only=True)
    asset_detail = serializers.SerializerMethodField()
    # Django's own get_FOO_display(), generated from MovementTracking's choices — not a UDF.
    movement_type_label = serializers.CharField(source="get_movement_type_display", read_only=True)
    # force_closed_by/force_closure_comments are only ever set on a manually
    # force-closed step (see TransferStatusAutomationService._record_force_closure) -
    # both are null/None on a real RFID-scanned row.
    force_closed_by_detail = UserDropDownSerializer(source="force_closed_by", read_only=True)
    force_closure_comments = serializers.CharField(read_only=True, allow_null=True)

    class Meta:
        model = MovementSession
        fields = [
            "reader_detail",
            "scanned_at",
            "reader_type_label",
            "vehicle_tracking",
            "vehicle_detail",
            "asset_detail",
            "movement_type_label",
            "force_closed_by_detail",
            "force_closure_comments",
        ]

    def get_asset_detail(self, obj):
        if not obj.asset:
            return None
        return {
            "asset_tag": obj.asset.asset_tag,
            "rfid_epc_id": obj.asset.rfid_epc_id if obj.asset else None,
        }


# ===========================================================================
# 13. Unregistered Asset Movement Report
# ===========================================================================

class ReportUnregisteredAssetMovementSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Report serializer for the Unregistered Asset Movement Report - assets
    or vehicles scanned at an Entry/Exit reader with no authorized
    transfer/activity behind the scan (MovementSession.is_authorized=False,
    written by GateScanMatchingService._unmatched_session). Structurally
    identical to ReportReaderWiseAssetSerializer (same root model, same
    reader/vehicle/asset detail shape) - just over the unauthorized half of
    the same MovementSession rows, and without vehicle_tracking, since an
    unmatched scan is always either a bare asset or a bare vehicle, never a
    vehicle-with-carried-assets combination (that combination only arises
    from GateScanMatchingService's matched path).
    """

    reader_detail = _ReaderDetailSerializer(source="reader", read_only=True)
    scanned_at = serializers.DateTimeField(read_only=True)
    reader_type_label = serializers.CharField(source="reader.get_reader_type_display", read_only=True)
    vehicle_detail = _VehicleDetailSerializer(source="vehicle", read_only=True)
    asset_detail = serializers.SerializerMethodField()

    class Meta:
        model = MovementSession
        fields = [
            "reader_detail",
            "scanned_at",
            "reader_type_label",
            "vehicle_detail",
            "asset_detail",
        ]

    def get_asset_detail(self, obj):
        if not obj.asset:
            return None
        return {
            "asset_tag": obj.asset.asset_tag,
            "rfid_epc_id": obj.asset.rfid_epc_id if obj.asset else None,
        }
