import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.storage.mixins import DocumentModelMixin
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

User = get_user_model()

class TransferReason(models.TextChoices):
    """
    Choices for asset transfer reasons.
    """
    RELOCATION = 'relocation', _('Relocation')
    REASSIGNMENT = 'reassignment', _('Reassignment')
    MAINTENANCE = 'maintenance', _('Maintenance')
    DISPOSAL = 'disposal', _('Disposal')
    RETURN = 'return', _('Return to Store')
    OTHER = 'other', _('Other')

class TransferStatus(models.TextChoices):
    """
    Choices for asset transfer status.
    """
    DRAFT = 'draft', _('Draft')
    PENDING = 'pending', _('Pending Approval')
    APPROVED = 'approved', _('Approved')
    CHECKED_OUT = 'checked_out', _('Checked Out')
    CHECKED_IN = 'checked_in', _('Checked In')
    COMPLETED = 'completed', _('Completed')
    REJECTED = 'rejected', _('Rejected')
    CANCELLED = 'cancelled', _('Cancelled')

    @classmethod
    def open_statuses(cls):
        """Statuses representing a transfer request that is still in flight."""
        return [s for s in cls.values if s not in (cls.COMPLETED, cls.REJECTED, cls.CANCELLED)]

    @classmethod
    def scan_actionable_statuses(cls):
        """Statuses an RFID scan can act on to progress check-out/check-in."""
        return [cls.APPROVED, cls.CHECKED_OUT]

class TrackingType(models.TextChoices):
    """
    Choices for movement tracking type.
    """
    VEHICLE = 'vehicle', _('Vehicle')
    ASSET = 'asset', _('Asset')

class AssetTransferRequest(CustomFieldSchemaMixin, CustomFieldModelMixin, DocumentModelMixin, models.Model):
    """
    Model for asset transfer requests.
    """
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "to_location",       "label": "To Location",       "is_mandatory": True},
        {"slug": "reason",            "label": "Reason",            "is_mandatory": True},
        {"slug": "transfer_cost",     "label": "Cost",              "is_mandatory": False},
        {"slug": "target_department", "label": "Target Department", "is_mandatory": False},
        {"slug": "target_custodian",  "label": "Target Custodian",  "is_mandatory": False},
        {"slug": "comments",          "label": "Comments",          "is_mandatory": False},
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_transfer_requests",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )

    reason = models.CharField(
        _("Transfer Reason"),
        max_length=50,
        choices=TransferReason.choices,
        default=TransferReason.RELOCATION
    )
    
    to_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="transfer_requests_to",
        verbose_name=_("To Location"),
        blank=True,
        null=True,
    )
    
    target_custodian = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="target_custodian_transfer_requests",
        verbose_name=_("Target Custodian"),
        blank=True,
        null=True,
    )

    target_department = models.ForeignKey(
        "company.Department",
        on_delete=models.SET_NULL,
        related_name="target_department_transfer_requests",
        verbose_name=_("Target Department"),
        blank=True,
        null=True,
    )
    transfer_cost = models.DecimalField(
        _("Transfer Cost"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=TransferStatus.choices,
        default=TransferStatus.DRAFT
    )
    
    # RFID Vehicle tracking fields
    movement_tracking_enabled = models.BooleanField(
        _("Movement Tracking Enabled"),
        default=False
    )
    tracking_type = models.CharField(
        _("Tracking Type"),
        max_length=20,
        choices=TrackingType.choices,
        null=True,
        blank=True
    )
    vehicle = models.ForeignKey(
        "rfid.Vehicle",
        on_delete=models.SET_NULL,
        related_name="asset_transfers",
        verbose_name=_("Vehicle"),
        null=True,
        blank=True
    )
    workflow_instance = models.ForeignKey(
        "workflows.WorkflowTransaction",
        on_delete=models.SET_NULL,
        related_name="asset_transfer_requests",
        verbose_name=_("Workflow Instance"),
        blank=True,
        null=True,
    )
    permit = models.ForeignKey(
        "permits.Permit",
        on_delete=models.SET_NULL,
        related_name="asset_transfer_requests",
        verbose_name=_("Permit"),
        null=True,
        blank=True,
    )
    comments = models.TextField(_("Comments"), blank=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_transfer_requests",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    completed_at = models.DateTimeField(_("Completed At"), blank=True, null=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Transfer Request")
        verbose_name_plural = _("Asset Transfer Requests")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["to_location"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["created_by"]),
        ]

    def __str__(self):
        return f"Transfer Request {self.id} - {self.get_status_display()}"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.transfers.serializers import AssetTransferRequestSerializer
        return AssetTransferRequestSerializer
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        mappings = ModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        """
        from apps.assets.transfers.models import AssetTransferRequestDetail
        NESTED_MAPPING = {
            "details[*]": AssetTransferRequestDetail,
        }

        mappings = {}
        for key, nested_model in NESTED_MAPPING.items():
            nested_mappings = nested_model.get_workflow_field_mappings()
            for nested_fn, nested_fv in nested_mappings.items():
                mappings[f"{key}.{nested_fn}"] = nested_fv

        return mappings

    @classmethod
    def get_workflow_field_exclusions(cls, hidden_slugs=None):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        Includes the standard fields hidden in Custom Forms.
        """
        return cls.exclude_hidden_system_fields([], hidden_slugs)

class AssetTransferRequestDetail(models.Model):
    """
    Model for Asset Transfer Request Details.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transfer_request = models.ForeignKey(
        "AssetTransferRequest",
        on_delete=models.CASCADE,
        related_name="details",
        verbose_name=_("Transfer Request"),
    )
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="transfer_request_details",
        verbose_name=_("Asset"),
    )

    from_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="transfer_request_details_from",
        verbose_name=_("From Location"),
        blank=True,
        null=True,
    )

    current_custodian = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="transfer_request_details_custodian",
        verbose_name=_("Current Custodian"),
        blank=True,
        null=True,
    )

    current_department = models.ForeignKey(
        "company.Department",
        on_delete=models.SET_NULL,
        related_name="transfer_request_details_department",
        verbose_name=_("Current Department"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Transfer Request Detail")
        verbose_name_plural = _("Asset Transfer Request Details")
        ordering = ["-id"]
        indexes = [
            models.Index(fields=["transfer_request"]),
            models.Index(fields=["asset"]),
        ]

    def __str__(self):
        return f"Detail for {self.asset.asset_name} in {self.transfer_request}"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.transfers.serializers import AssetTransferRequestDetailSerializer
        return AssetTransferRequestDetailSerializer
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        mappings = ModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        """
        return {}

    @classmethod
    def get_workflow_field_exclusions(cls):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        """
        return []



class AssetTransferHistory(models.Model):
    """
    Model for asset transfer history.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="transfer_history",
        verbose_name=_("Asset"),
    )
    transfer_date = models.DateField(_("Transfer Date"))
    from_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="transfers_from",
        verbose_name=_("From Location"),
        blank=True,
        null=True,
    )
    to_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="transfers_to",
        verbose_name=_("To Location"),
        blank=True,
        null=True,
    )
    back_to_store = models.BooleanField(_("Back to Store"), default=False)
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="asset_transfers",
        verbose_name=_("Assigned To"),
        blank=True,
        null=True,
    )
    department = models.ForeignKey(
        "company.Department",
        on_delete=models.SET_NULL,
        related_name="asset_transfers",
        verbose_name=_("Department"),
        blank=True,
        null=True,
    )
    transfer_cost = models.DecimalField(
        _("Transfer Cost"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    reason = models.CharField(
        _("Transfer Reason"),
        max_length=50,
        choices=TransferReason.choices,
        default=TransferReason.RELOCATION
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=TransferStatus.choices,
        default=TransferStatus.COMPLETED
    )
    workflow_instance = models.ForeignKey(
        "workflows.WorkflowTransaction",
        on_delete=models.SET_NULL,
        related_name="asset_transfers",
        verbose_name=_("Workflow Instance"),
        blank=True,
        null=True,
    )
    comments = models.TextField(_("Comments"), blank=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_transfers",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Transfer History")
        verbose_name_plural = _("Asset Transfer History")
        ordering = ["-transfer_date"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["transfer_date"]),
            models.Index(fields=["from_location"]),
            models.Index(fields=["to_location"]),
            models.Index(fields=["assigned_to"]),
            models.Index(fields=["department"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Transfer on {self.transfer_date}"


