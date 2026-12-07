import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.enums import PermissionEntityType
from apps.core.managers import CompanyManager

User = get_user_model()


class BulkUpload(models.Model):
    """
    Model for tracking bulk upload files and their processing results.
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PROCESSING = "processing", _("Processing")
        SUCCESS = "success", _("Success")
        FAILED = "failed", _("Failed")
        PARTIAL_SUCCESS = "partial_success", _("Partial Success")

    class BUAction(models.TextChoices):
        ADD = "add", _("Create")
        EDIT = "edit", _("Update")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file_name = models.CharField(_("File Name"), max_length=255, null=False, blank=False)
    file_path = models.TextField(_("File Path"), null=False, blank=False)
    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="bulk_uploads",
        verbose_name=_("Document"),
        null=True,
        blank=True,
    )
    zip_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="zip_bulk_uploads",
        verbose_name=_("ZIP Document"),
        null=True,
        blank=True,
    )
    entity_type = models.CharField(
        _("Entity Type"),
        max_length=50,
        choices=[(e.value, e.name) for e in PermissionEntityType],
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    data = models.JSONField(
        _("Data"),
        help_text=_("Stores uploaded data and validation results"),
        blank=True,
        null=True,
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="bulk_uploads",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )

    # timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    # user tracking
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="bulk_uploads_created",
        verbose_name=_("Created By"),
        null=True,
        blank=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="bulk_uploads_updated",
        verbose_name=_("Updated By"),
        null=True,
        blank=True,
    )

    action = models.CharField(
        _("Action"),
        max_length=10,
        choices=BUAction.choices,
        default=BUAction.ADD,
    )
    objects = CompanyManager()

    class Meta:
        verbose_name = _("Bulk Upload")
        verbose_name_plural = _("Bulk Uploads")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file_name} ({self.entity_type})"