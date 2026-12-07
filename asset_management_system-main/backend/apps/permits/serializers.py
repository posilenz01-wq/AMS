# apps/permits/serializers.py

from asyncio.log import logger

from rest_framework import serializers

from apps.permits.models import Permit

class TransferPermitDetailsSerializer(serializers.Serializer):
    request_id = serializers.UUIDField(source="id")
    raised_date = serializers.DateTimeField(source="created_at")
    reason = serializers.CharField()
    comments = serializers.CharField()
    destination_location = serializers.SerializerMethodField()
    destination_department = serializers.SerializerMethodField()
    assigned_user = serializers.SerializerMethodField()
    requestor_name = serializers.SerializerMethodField()
    requestor_role = serializers.SerializerMethodField()
    approver_names = serializers.SerializerMethodField()
    approver_roles = serializers.SerializerMethodField()
    approved_on = serializers.DateTimeField(source="created_at")
    assets = serializers.SerializerMethodField()

    def _get_details(self, obj):
        if not hasattr(obj, "_details_cache"):
            obj._details_cache = list(
                obj.details.select_related(
                    "asset",
                    "from_location",
                    "current_department",
                    "asset__assigned_to",
                ).all()
            )

        return obj._details_cache

    def get_destination_location(self, obj):
        return (
            obj.to_location.location_hierarchy
            if obj.to_location
            else ""
        )
    
    def get_destination_department(self, obj):
        if obj.target_department:
            return obj.target_department.name

        departments = [
            detail.current_department.name
            for detail in self._get_details(obj)
            if detail.current_department
        ]

        return "<br/>".join(dict.fromkeys(departments))

    def get_assigned_user(self, obj):
        if not obj.target_custodian:
            return ""

        return (
            obj.target_custodian.get_full_name()
            or obj.target_custodian.username
        )

    def get_requestor_name(self, obj):
        return obj.created_by.get_full_name()


    def get_approver_names(self, obj):
        return obj.created_by.get_full_name()
    
    def get_approver_roles(self, obj):
        if not obj.created_by:
            return ""

        assignment = next(iter(obj.created_by.role_assignments.all()), None)

        return assignment.role.name if assignment else ""
    

    def get_requestor_role(self, obj):
        if not obj.created_by:
            return ""

        assignment = next(iter(obj.created_by.role_assignments.all()), None)

        return assignment.role.name if assignment else ""

    def get_assets(self, obj):
        details = self._get_details(obj)

        return [
            {
                "id": detail.asset.id,
                "asset_name": detail.asset.asset_name,
                "asset_tag": detail.asset.asset_tag,
                "asset_location": (
                    detail.from_location.location_hierarchy
                    if detail.from_location
                    else ""
                ),
                "asset_department": (
                    detail.current_department.name
                    if detail.current_department
                    else ""
                ),
                "assigned_to": (
                    detail.asset.assigned_to.get_full_name()
                    or detail.asset.assigned_to.username
                    if detail.asset and detail.asset.assigned_to
                    else ""
                ),
            }
            for detail in details
        ]

class DisposalPermitDetailsSerializer(serializers.Serializer):
    request_id = serializers.UUIDField(source="id")
    disposal_request_date = serializers.DateTimeField(source="created_at")
    reason = serializers.SerializerMethodField()
    requestor_name = serializers.SerializerMethodField()
    requestor_role = serializers.SerializerMethodField()
    approver_names = serializers.SerializerMethodField()
    approver_roles = serializers.SerializerMethodField()
    approved_on = serializers.DateTimeField(source="created_at")
    assets = serializers.SerializerMethodField()

    def _get_details(self, obj):
        if not hasattr(obj, "_details_cache"):
            obj._details_cache = list(
                obj.details.select_related(
                    "asset",
                    "asset__location",
                    "asset__department",
                ).all()
            )

        return obj._details_cache

    def get_reason(self, obj):
        details = self._get_details(obj)

        return "<br/>".join(
            detail.reason
            for detail in details
            if detail.reason
        )

    def get_requestor_name(self, obj):
        return obj.created_by.get_full_name()

    def get_requestor_role(self, obj):
        if not obj.created_by:
            return ""

        assignment = next(iter(obj.created_by.role_assignments.all()), None)

        return assignment.role.name if assignment else ""


    def get_approver_names(self, obj):
        return obj.created_by.get_full_name()

    def get_approver_roles(self, obj):
        if not obj.created_by:
            return ""

        assignment = next(iter(obj.created_by.role_assignments.all()), None)

        return assignment.role.name if assignment else ""

    def get_assets(self, obj):
        details = self._get_details(obj)

        return [
            {
                "id": detail.asset.id,
                "asset_name": detail.asset.asset_name,
                "asset_tag": detail.asset.asset_tag,
                "asset_location": (
                    detail.asset.location.location_hierarchy
                    if detail.asset and detail.asset.location
                    else ""
                ),
                "asset_department": (
                    detail.asset.department.name
                    if detail.asset and detail.asset.department
                    else ""
                ),
            }
            for detail in details
        ]
    
class ActivityPermitDetailsSerializer(serializers.Serializer):
    task_id = serializers.IntegerField(source="id")
    schedule_name = serializers.SerializerMethodField()
    activity_type = serializers.SerializerMethodField()
    due_date = serializers.DateField()
    users = serializers.SerializerMethodField()
    assets = serializers.SerializerMethodField()

    def get_schedule_name(self, obj):
        return obj.schedule.name if obj.schedule else ""

    def get_activity_type(self, obj):
        return obj.activity_type.name if obj.activity_type else ""

    def get_users(self, obj):
        return [{"user_name": obj.user_group.name}] if obj.user_group else []

    def get_assets(self, obj):
        if not obj.asset:
            return []

        return [{
            "id": obj.asset.id,
            "asset_tag": obj.asset.asset_tag,
            "asset_name": obj.asset.asset_name,
        }]


class PermitSerializer(serializers.ModelSerializer):

    class Meta:
        model = Permit
        fields = (
            "id",
            "permit_number",
            "permit_type",
            "document",
            "created_at",
        )

class PermitMobileSerializer(serializers.ModelSerializer):

    class Meta:
        model = Permit
        fields = (
            "id",
            "permit_number",
            "permit_type",
            "document",
            "created_at",
        )

