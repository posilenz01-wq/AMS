import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()





class Company(SystemFieldMixin, models.Model):
    """
    Model for companies.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True, null=True)
    parent_company = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="child_companies",
        verbose_name=_("Parent Company"),
        blank=True,
        null=True,
    )

    # Auth0 fields
    organization_id = models.CharField(
        _("Organization ID"),
        max_length=255,
        blank=True,
        null=True,
        help_text=_("Auth0 organization ID"),
    )
    
    # SSO fields
    sso_enabled = models.BooleanField(_("SSO Enabled"), default=False)
    sso_provider = models.CharField(_("SSO Provider"), max_length=50, blank=True, null=True)
    sso_connection_id = models.CharField(_("SSO Connection ID"), max_length=255, blank=True, null=True)
    sso_settings = models.JSONField(_("SSO Settings"), blank=True, null=True)

    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(table_name="company_company_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_companies",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_companies",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["parent_company"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return str(self.name)


class CompanyProfile(models.Model):
    """
    Additional profile information for companies.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name="profile", verbose_name=_("Company"))
    logo = models.ForeignKey(
        "documents.Document", 
        on_delete=models.SET_NULL,
        related_name="company_logos",
        verbose_name=_("Logo"),
        blank=True, 
        null=True,
    )
    currency_code = models.CharField(
        _("Currency Code"), max_length=3, blank=True, null=True
    )

    objects = CompanyManager()
    
    def __str__(self):
        """
        Return a string representation of the profile.

        Returns:
            str: The company's name.
        """
        return str(self.company)


class Department(SystemFieldMixin, models.Model):
    """
    Model for departments.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    department_code = models.CharField(
        _("Department Code"), max_length=50, blank=True, null=True
    )
    description = models.TextField(_("Description"), blank=True, null=True)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="departments",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="company_department_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_departments",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_departments",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Department")
        verbose_name_plural = _("Departments")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_department_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["department_code"]),
        ]

    def __str__(self):
        return str(f"{self.name} ({self.company.name})")
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a department is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.company.serializers import DepartmentSerializer
        return DepartmentSerializer
    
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

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.company.serializers import DepartmentSerializer
        return DepartmentSerializer
    
    @classmethod
    def get_bu_field_mappings(cls):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_bu_nested_field_mappings"):
            nested_mappings = cls.get_bu_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings

    @classmethod
    def get_bu_nested_mappings(cls):
        """
        Return a mapping of nested model to bulk update for this model.
        """
        return {}

    @classmethod
    def get_bu_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to bulk update fields for this model.
        This is used to ensure that the correct nested fields are tracked in bulk update operations.
        """

        return {}

    @classmethod
    def get_bu_field_exclusions(cls):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        """
        return []

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (non-patchable fields)."""
        return []


class AssetIDConfiguration(models.Model):
    """
    Configuration for Asset ID generation.
    """

    company = models.ForeignKey(Company, on_delete=models.SET_NULL, blank=True, null=True, verbose_name=_("Company"))
    use_category = models.BooleanField(_("Use Category"), default=True)
    use_serial_no = models.BooleanField(_("Use Serial No"), default=True)
    use_timestamp = models.BooleanField(_("Use Timestamp"), default=False)
    use_2_digit_year = models.BooleanField(_("Use 2-Digit Year"), default=False)
    use_4_digit_year = models.BooleanField(_("Use 4-Digit Year"), default=False)
    use_num_month = models.BooleanField(_("Use Numeric Month"), default=False)
    use_char_month = models.BooleanField(_("Use Character Month"), default=False)
    length_of_category = models.PositiveIntegerField(_("Length of Category"), default=3)
    length_of_serial_no = models.PositiveIntegerField(_("Length of Serial No"), default=7)
    length_of_char_month = models.PositiveIntegerField(_("Length of Character Month"), default=3)
    total_length = models.PositiveIntegerField(_("Total Length"), default=20)
    is_active = models.BooleanField(_("Is Active"), default=True)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User, 
        verbose_name=_("Created By"),
        related_name="created_asset_id_configurations", 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
        )
    updated_by = models.ForeignKey(
        User, 
        verbose_name=_("Updated By"), 
        related_name="updated_asset_id_configurations", 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
        )
    
    objects = CompanyManager()

    class Meta:
        db_table = 'asset_id_configuration'
        verbose_name = _("Asset ID Configuration")
        verbose_name_plural = _("Asset ID Configurations")
        ordering = ['-created_at', 'company']
        
