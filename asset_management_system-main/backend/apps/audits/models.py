import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin


class AuditType(models.TextChoices):
    SELF = 'self', _('Self Audit')
    AIDED = 'aided', _('Aided Audit')


class AuditScope(models.TextChoices):
    SPECIFIC = 'specific', _('Specific Asset')
    DETAILED = 'detailed', _('Detailed Audit')


class AuditStatus(models.TextChoices):
    PENDING = 'pending', _('Pending')
    IN_PROGRESS = 'in_progress', _('In Progress')
    PENDING_REVERIFIER = 'pending_reverifier', _('Pending with Reverifier')
    COMPLETED = 'completed', _('Completed')
    EXPIRED = 'expired', _('Expired')


class AuditAssetStatus(models.TextChoices):
    NO_ACTION = 'no_action', _('No Action')
    PRESENT = 'present', _('Present')
    NOT_PRESENT = 'not_present', _('Not Present')
    INVALID = 'invalid', _('Invalid Asset')
    EXTRA = 'extra', _('Extra Asset')


class AuditScanType(models.TextChoices):
    BARCODE = 'barcode', _('Barcode')
    RFID    = 'rfid',    _('RFID')
    MANUAL  = 'manual',  _('Manual')
    SYSTEM  = 'system',  _('System')


class AuditRequest(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    """
    Model to store audit request information.
    
    This model represents an audit request in the system, which can be either a self-audit
    or an aided audit, and can target specific assets or be a detailed audit based on filters.
    """
    SYSTEM_FIELD_DEFINITIONS = []

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="audit_requests",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    name = models.CharField(max_length=255, unique=True, verbose_name=_("Name"))
    audit_type = models.CharField(max_length=10, choices=AuditType.choices, verbose_name=_("Audit Type"))
    audit_scope = models.CharField(max_length=10, choices=AuditScope.choices, verbose_name=_("Audit Scope"))
    start_date = models.DateField(verbose_name=_("Start Date"))
    end_date = models.DateField(verbose_name=_("End Date"))
    status = models.CharField(
        max_length=20, 
        choices=AuditStatus.choices, 
        default=AuditStatus.PENDING,
        verbose_name=_("Status")
    )
    visible_fields = models.JSONField(default=list, verbose_name=_("Visible Fields"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='created_audits',
        verbose_name=_("Created By")
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))
    assigned_auditor = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_audits',
        verbose_name=_("Assigned Auditor")
    )
    re_verifier = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='reverifier_audits',
        verbose_name=_("Re-Verifier")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Audit Request')
        verbose_name_plural = _('Audit Requests')
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class DetailedAuditConfig(models.Model):
    """
    Model to store detailed audit configuration.
    
    This model represents the configuration for a detailed audit, which includes
    filters for categories, locations, departments, statuses, and conditions.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit_request = models.OneToOneField(
        AuditRequest,
        on_delete=models.CASCADE,
        related_name='detailed_config',
        verbose_name=_("Audit Request")
    )
    # Using string references for now as these models might not exist yet
    # These will be properly connected when the referenced models are implemented
    categories = models.JSONField(default=list, help_text="List of asset category IDs", verbose_name=_("Categories"))
    locations = models.JSONField(default=list, help_text="List of location IDs", verbose_name=_("Locations"))
    departments = models.JSONField(default=list, help_text="List of department IDs", verbose_name=_("Departments"))
    statuses = models.JSONField(default=list, verbose_name=_("Statuses"))
    conditions = models.JSONField(default=list, verbose_name=_("Conditions"))

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Detailed Audit Configuration')
        verbose_name_plural = _('Detailed Audit Configurations')

    def __str__(self):
        return f"Configuration for {self.audit_request.name}"


class AuditAsset(models.Model):
    """
    Model to store the relationship between audits and assets with verification status.
    
    This model represents an asset that is part of an audit, along with its verification
    status, who verified it, when it was verified, and any remarks.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit_request = models.ForeignKey(
        AuditRequest,
        on_delete=models.CASCADE,
        related_name='audit_assets',
        verbose_name=_("Audit Request")
    )
    specific_config = models.ForeignKey(
        'SpecificAssetAuditConfig',
        on_delete=models.CASCADE,
        related_name='audit_assets',
        null=True,
        blank=True,
        verbose_name=_("Specific Config")
    )
    asset = models.ForeignKey(
        'assets.Asset',
        on_delete=models.CASCADE,
        related_name='audit_instances',
        null=True,
        blank=True,
        verbose_name=_("Asset")
    )
    scanned_tag = models.CharField(
        _("Scanned Tag"), max_length=100, blank=True, default=''
    )
    scan_type = models.CharField(
        _("Scan Type"),
        max_length=10,
        choices=AuditScanType.choices,
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=15,
        choices=AuditAssetStatus.choices,
        default=AuditAssetStatus.NO_ACTION,
        verbose_name=_("Status")
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_assets',
        verbose_name=_("Verified By")
    )
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Verified At"))
    remarks = models.TextField(blank=True, verbose_name=_("Remarks"))

    # Depreciating "is_extra_asset" field in favor of using the "status" field to indicate if an asset is extra or not.
    is_extra_asset = models.BooleanField(default=False, verbose_name=_("Is Extra Asset"))

    # Fields populated when an asset is marked INVALID during validate_assets
    scanned_latitude = models.DecimalField(
        _("Scanned Latitude"), max_digits=15, decimal_places=6, null=True, blank=True
    )
    scanned_longitude = models.DecimalField(
        _("Scanned Longitude"), max_digits=15, decimal_places=6, null=True, blank=True
    )
    scanned_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invalid_audit_assets",
        verbose_name=_("Scanned Location"),
    )

    reverified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reverified_assets',
        verbose_name=_("Reverified By")
    )
    reverified_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Reverified At"))
    reverification_remarks = models.TextField(blank=True, verbose_name=_("Reverification Remarks"))

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Audit Asset')
        verbose_name_plural = _('Audit Assets')
        unique_together = ('audit_request', 'asset')

    def __str__(self):
        identifier = self.scanned_tag if not self.asset else str(self.asset)
        return f"{identifier} in {self.audit_request.name}"


class SpecificAssetAuditConfig(models.Model):
    """
    Model to store specific asset audit configuration.
    
    This model represents the configuration for a specific asset audit, which includes
    a list of specific assets to be audited.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit_request = models.OneToOneField(
        AuditRequest,
        on_delete=models.CASCADE,
        related_name='specific_config',
        verbose_name=_("Audit Request")
    )
    # Using string reference for the Asset model as it might not exist yet
    # This will be properly connected when the Asset model is implemented
    assets = models.ManyToManyField(
        'assets.Asset',
        through='AuditAsset',
        related_name='audit_configs',
        verbose_name=_("Assets")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Specific Asset Audit Configuration')
        verbose_name_plural = _('Specific Asset Audit Configurations')

    def __str__(self):
        return f"Configuration for {self.audit_request.name}"

# this table will be removed in future releases
class AuditStatusHistory(models.Model):
    """
    Model to track audit status changes.
    
    This model represents a history entry for an audit status change, including
    who changed the status, when it was changed, and any comments about the change.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit_request = models.ForeignKey(
        AuditRequest,
        on_delete=models.CASCADE,
        related_name='status_history',
        verbose_name=_("Audit Request")
    )
    status = models.CharField(
        max_length=20,
        choices=AuditStatus.choices,
        verbose_name=_("Status")
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_status_changes',
        verbose_name=_("Changed By")
    )
    changed_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Changed At"))
    comments = models.TextField(blank=True, verbose_name=_("Comments"))

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Audit Status History')
        verbose_name_plural = _('Audit Status Histories')
        ordering = ['-changed_at']

    def __str__(self):
        return f"{self.audit_request.name} - {self.get_status_display()} - {self.changed_at}"