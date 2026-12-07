"""
Models for asset disposals.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
import uuid
from apps.assets.models import Asset
from apps.core.storage.mixins import DocumentModelMixin
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

User = get_user_model()


class DisposalStatus(models.TextChoices):
    """
    Status choices for asset disposal requests.
    """
    DRAFT = 'draft', _('Draft')
    PENDING = 'pending', _('Pending')
    APPROVED = 'approved', _('Approved')
    REJECTED = 'rejected', _('Rejected')
    COMPLETED = 'completed', _('Completed')
    CANCELLED = 'cancelled', _('Cancelled')

    @classmethod
    def open_statuses(cls):
        """Statuses representing a disposal request that is still in flight."""
        return [s for s in cls.values if s not in (cls.REJECTED, cls.COMPLETED, cls.CANCELLED)]

class DisposalReason(models.TextChoices):
    """
    Reason choices for asset disposal requests.
    """
    OBSOLETE = 'obsolete', _('Obsolete')
    DAMAGED = 'damaged', _('Damaged')
    SOLD = 'sold', _('Sold')
    DONATED = 'donated', _('Donated')
    RECYCLED = 'recycled', _('Recycled')
    OTHER = 'other', _('Other')

class AssetDisposalRequest(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    """
    Model for asset disposal requests.
    """
    SYSTEM_FIELD_DEFINITIONS = []

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_disposal_requests",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=DisposalStatus.choices,
        default=DisposalStatus.DRAFT,
        verbose_name=_('Status')
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_disposal_requests',
        verbose_name=_('Created By')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created At')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Updated At')
    )
    workflow_instance = models.ForeignKey(
        'workflows.WorkflowTransaction',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='asset_disposals',
        verbose_name=_('Workflow Instance')
    )
    permit = models.ForeignKey(
        "permits.Permit",
        on_delete=models.SET_NULL,
        related_name="asset_disposal_requests",
        verbose_name=_("Permit"),
        null=True,
        blank=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Asset Disposal Request')
        verbose_name_plural = _('Asset Disposal Requests')
        ordering = ['-created_at']

    def __str__(self):
        return f"Disposal Request {self.id} - {self.get_status_display()}"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.disposals.serializers import AssetDisposalRequestSerializer
        return AssetDisposalRequestSerializer
    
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
        from apps.assets.disposals.models import AssetDisposalRequestDetail
        
        NESTED_MAPPING = {
            'details[*]' : AssetDisposalRequestDetail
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


class AssetDisposalRequestDetail(DocumentModelMixin, models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    asset_disposal_request = models.ForeignKey(
        AssetDisposalRequest,
        on_delete=models.CASCADE,
        related_name="details",
        verbose_name=_('Asset Disposal Request'),
        null=True,
        blank=True
    )
    asset = models.ForeignKey(
        'assets.Asset',
        on_delete=models.CASCADE,
        related_name="disposal_details",
        verbose_name=_('Asset')
    )
    
    disposal_date = models.DateField(
        verbose_name=_('Disposal Date')
    )
    sold_value = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_('Sold Value')
    )
    calculated_depreciation_value = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name=_('Calculated Depreciation Value')
    )
    reason = models.CharField(
        max_length=255,
        choices=DisposalReason.choices,
        default=DisposalReason.OTHER,
        verbose_name=_('Reason')
    )
    comments = models.TextField(
        blank=True,
        verbose_name=_('Comments')
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _('Asset Disposal Request Detail')
        verbose_name_plural = _('Asset Disposal Request Details')
        ordering = ['-disposal_date']

    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.disposals.serializers import AssetDisposalRequestDetailSerializer
        return AssetDisposalRequestDetailSerializer 
    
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