
"""
Models for the schedule app.
"""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.core.managers import CompanyManager
from apps.core.storage.mixins import DocumentModelMixin

User = get_user_model()


class ScheduleStatus(models.TextChoices):
    """
    Status choices for Schedule.
    """
    INACTIVE = 'INACTIVE', _('Inactive')
    ACTIVE = 'ACTIVE', _('Active')
    COMPLETED = 'COMPLETED', _('Completed')
    CANCELLED = 'CANCELLED', _('Cancelled')


class ActivitySLAStatus(models.TextChoices):
    """
    SLA status choices for Activity.
    """
    ON_TIME = 'ON_TIME', _('On Time')
    AT_RISK = 'AT_RISK', _('At Risk')
    BREACHED = 'BREACHED', _('Breached')


class ActivityStatus(models.TextChoices):
    """
    Status choices for Activity.
    """
    PENDING = 'PENDING', _('Pending')
    IN_PROGRESS = 'IN_PROGRESS', _('In Progress')
    PAUSED = 'PAUSED', _('Paused')
    COMPLETED = 'COMPLETED', _('Completed')
    CANCELLED = 'CANCELLED', _('Cancelled')
    BREACHED = 'BREACHED', _('Breached')

    @classmethod
    def open_statuses(cls):
        """Statuses representing an activity that is still in flight."""
        return [s for s in cls.values if s not in (cls.COMPLETED, cls.CANCELLED, cls.BREACHED)]

    @classmethod
    def executing_statuses(cls):
        """
        Statuses representing an activity that is actively occupying the
        asset. Narrower than open_statuses(): a PENDING activity has been
        generated/scheduled but nobody has started work on it yet, so it
        must not block a Transfer/Disposal from being approved - only once
        it's IN_PROGRESS or PAUSED does it count as a concurrent transaction
        on the asset.
        """
        return [cls.IN_PROGRESS, cls.PAUSED]

    @classmethod
    def scan_actionable_statuses(cls):
        """
        Statuses an RFID gate scan can act on. PENDING is excluded: per the RFID
        enhancement spec's "Check-out before initiation" validation scenario, a
        scan on an asset/vehicle before the user has run start() (PENDING ->
        IN_PROGRESS) must not be claimed by the activity - it should fall
        through to the Unregistered Asset Movement Report instead, mirroring
        TransferStatus.scan_actionable_statuses() excluding DRAFT/PENDING.
        """
        return [cls.IN_PROGRESS, cls.PAUSED]


class TrackingType(models.TextChoices):
    """
    Choices for movement tracking type, shared by Schedule and Activity.
    """
    VEHICLE = 'vehicle', _('Vehicle Tracking')
    ASSET = 'asset', _('Asset Tracking')


class UserGroup(models.Model):
    """
    Model for user groups used in scheduling.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("User Group ID")
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="user_groups",
        blank=True,
        null=True,
        verbose_name=_("Company")
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), null=True, blank=True)
    is_external = models.BooleanField(_("External Group"), default=False)
    # DEPRECATED: no longer used for schedule masters (superseded by is_deleted).
    # Left in place to avoid an out-of-band migration; drop this field in the
    # next schedule app migration cleanup.
    is_active = models.BooleanField(_("Active"), default=True)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_user_groups",
        blank=True,
        null=True,
        verbose_name=_("Created By")
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_user_groups",
        blank=True,
        null=True,
        verbose_name=_("Updated By")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Group")
        verbose_name_plural = _("User Groups")
        ordering = ["company", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_user_group_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["company"], name="idx_ug_company"),
            models.Index(fields=["name"], name="idx_ug_name"),
            models.Index(fields=["is_deleted"], name="idx_ug_is_deleted"),
        ]

    def __str__(self):
        return f"{self.name}"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a user group is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']


class UserGroupMember(models.Model):
    """
    Model for user group members.
    """
    user_group = models.ForeignKey(
        UserGroup,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name=_("User Group")
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="user_groups",
        verbose_name=_("User")
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Group Member")
        verbose_name_plural = _("User Group Members")
        unique_together = [["user_group", "user"]]
        indexes = [
            models.Index(fields=["user_group"], name="idx_ugm_group"),
            models.Index(fields=["user"], name="idx_ugm_user"),
        ]

    def __str__(self):
        return f"{self.user} - {self.user_group.name}"


class CostTemplate(models.Model):
    """
    Model for cost templates.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Cost Template ID")
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="cost_templates",
        blank=True,
        null=True,
        verbose_name=_("Company")
    )
    name = models.CharField(_("Name"), max_length=100)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_cost_templates",
        blank=True,
        null=True,
        verbose_name=_("Created By")
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_cost_templates",
        blank=True,
        null=True,
        verbose_name=_("Updated By")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Cost Template")
        verbose_name_plural = _("Cost Templates")
        ordering = ["company", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_cost_template_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["company"], name="idx_ct_company"),
            models.Index(fields=["name"], name="idx_ct_name"),
            models.Index(fields=["is_deleted"], name="idx_ct_is_deleted"),
        ]

    def __str__(self):
        return f"{self.name}"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a cost template is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']


class CostTemplateItem(models.Model):
    """
    Model for cost template items.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Cost Template Item ID")
    )
    cost_template = models.ForeignKey(
        CostTemplate,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Cost Template")
    )
    label = models.CharField(_("Label"), max_length=100)
    is_mandatory = models.BooleanField(_("Mandatory"), default=False)
    display_order = models.IntegerField(_("Display Order"))
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Cost Template Item")
        verbose_name_plural = _("Cost Template Items")
        ordering = ["cost_template", "display_order"]
        unique_together = [["cost_template", "label"]]
        indexes = [
            models.Index(fields=["cost_template"], name="idx_cti_template"),
        ]

    def __str__(self):
        return f"{self.label} ({self.cost_template.name})"


class ChecklistTemplate(models.Model):
    """
    Model for checklist templates.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Checklist Template ID")
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="checklist_templates",
        blank=True,
        null=True,
        verbose_name=_("Company")
    )
    name = models.CharField(_("Name"), max_length=100)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_checklist_templates",
        blank=True,
        null=True,
        verbose_name=_("Created By")
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_checklist_templates",
        blank=True,
        null=True,
        verbose_name=_("Updated By")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Checklist Template")
        verbose_name_plural = _("Checklist Templates")
        ordering = ["company", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_checklist_template_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["company"], name="idx_chkt_company"),
            models.Index(fields=["name"], name="idx_chkt_name"),
            models.Index(fields=["is_deleted"], name="idx_chkt_is_deleted"),
        ]

    def __str__(self):
        return f"{self.name}"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a checklist template is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']


class ChecklistTemplateItem(models.Model):
    """
    Model for checklist template items.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Checklist Template Item ID")
    )
    checklist_template = models.ForeignKey(
        ChecklistTemplate,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Checklist Template")
    )
    question = models.CharField(_("Question"), max_length=255)
    display_order = models.IntegerField(_("Display Order"))
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Checklist Template Item")
        verbose_name_plural = _("Checklist Template Items")
        ordering = ["checklist_template", "display_order"]
        unique_together = [["checklist_template", "question"]]
        indexes = [
            models.Index(fields=["checklist_template"], name="idx_chkti_template"),
        ]

    def __str__(self):
        return f"{self.question} ({self.checklist_template.name})"


class Schedule(DocumentModelMixin, models.Model):
    """
    Model for schedules.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Schedule ID")
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    activity_type = models.ForeignKey(
        "master.ActivityType",
        on_delete=models.PROTECT,
        related_name="schedules",
        verbose_name=_("Activity Type")
    )
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.PROTECT,
        related_name="schedules",
        verbose_name=_("Asset"),
        null=True,
        blank=True
    )
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.PROTECT,
        related_name="schedules",
        verbose_name=_("Location"),
        null=True,
        blank=True
    )
    
    # Schedule details
    start_date = models.DateField(_("Start Date"), blank=True, null=True)
    frequency = models.IntegerField(_("Frequency (days)"), blank=True, null=True)
    end_date = models.DateField(_("End Date"), blank=True, null=True)
    
    # Assignment
    user_group = models.ForeignKey(
        UserGroup,
        on_delete=models.SET_NULL,
        related_name="schedules",
        blank=True,
        null=True,
        verbose_name=_("User Group")
    )
    
    # Notifications
    execution_before = models.IntegerField(
        _("Execution Before (days)"),
        blank=True,
        null=True,
        help_text=_("Days before due date to start execution")
    )
    reminder_before = models.IntegerField(
        _("Reminder Before (days)"),
        blank=True,
        null=True,
        help_text=_("Days before due date to send reminder")
    )
    
    # Templates
    cost_template = models.ForeignKey(
        CostTemplate,
        on_delete=models.SET_NULL,
        related_name="schedules",
        blank=True,
        null=True,
        verbose_name=_("Cost Template")
    )
    checklist_template = models.ForeignKey(
        ChecklistTemplate,
        on_delete=models.SET_NULL,
        related_name="schedules",
        blank=True,
        null=True,
        verbose_name=_("Checklist Template")
    )
    
    # Status
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=ScheduleStatus.choices,
        default=ScheduleStatus.ACTIVE
    )
    
    # Movement tracking
    movement_tracking_required = models.BooleanField(
        _("Movement Tracking Required"),
        default=False,
        help_text=_("Indicates if asset movements should be tracked for this schedule")
    )
    tracking_type = models.CharField(
        _("Tracking Type"),
        max_length=10,
        choices=TrackingType.choices,
        null=True,
        blank=True,
        help_text=_("Type of tracking to use when movement tracking is enabled")
    )
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_schedules",
        blank=True,
        null=True,
        verbose_name=_("Created By")
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_schedules",
        blank=True,
        null=True,
        verbose_name=_("Updated By")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Schedule")
        verbose_name_plural = _("Schedules")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["name"], name="idx_schedule_name"),
            models.Index(fields=["activity_type"], name="idx_schedule_activity_type"),
            models.Index(fields=["asset"], name="idx_schedule_asset"),
            models.Index(fields=["location"], name="idx_schedule_location"),
            models.Index(fields=["user_group"], name="idx_schedule_user_group"),
            models.Index(fields=["status"], name="idx_schedule_status"),
        ]

    def __str__(self):
        return f"{self.name} ({self.asset.asset_name})"


# TODO(attachment-cleanup): ScheduleAttachment was removed. It had no serializer/view/service
# usage anywhere — Schedule already inherits DocumentModelMixin (apps.core.storage.mixins) and
# every real serializer (ScheduleCreateSerializer, ScheduleDetailSerializer, etc.) exposes
# document_ids/documents_detail through that generic system instead. The frontend's
# `schedule.attachments` field (ScheduleEditPage.tsx) was never actually populated by the API.


class Activity(DocumentModelMixin, models.Model):
    """
    Model for activities generated from schedules.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Activity ID")
    )
    task_id = models.CharField(
        _("Task ID"),
        max_length=200,
        blank=True,
        null=True,
        db_index=True
    )
    schedule = models.ForeignKey(
        'Schedule',
        on_delete=models.CASCADE,
        related_name="activities",
        verbose_name=_("Schedule"),
        null=True,
        blank=True
    )
    is_one_off = models.BooleanField(
        _("One-Off Activity"),
        default=False,
        help_text=_("Indicates if this is a one-off activity not associated with a schedule")
    )
    activity_type = models.ForeignKey(
        "master.ActivityType",
        on_delete=models.PROTECT,
        related_name="activities",
        verbose_name=_("Activity Type")
    )
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.PROTECT,
        related_name="activities",
        verbose_name=_("Asset"),
        null=True,
        blank=True
    )
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.PROTECT,
        related_name="activities",
        verbose_name=_("Location"),
        null=True,
        blank=True
    )
    user_group = models.ForeignKey(
        UserGroup,
        on_delete=models.SET_NULL,
        related_name="activities",
        blank=True,
        null=True,
        verbose_name=_("User Group")
    )
    assigned_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="assigned_activities",
        blank=True,
        null=True,
        verbose_name=_("Assigned User")
    )
    original_asset_owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="original_owner_activities",
        blank=True,
        null=True,
        verbose_name=_("Original Asset Owner")
    )
    cost_template = models.ForeignKey(
        CostTemplate,
        on_delete=models.SET_NULL,
        related_name="activities",
        blank=True,
        null=True,
        verbose_name=_("Cost Template")
    )
    checklist_template = models.ForeignKey(
        ChecklistTemplate,
        on_delete=models.SET_NULL,
        related_name="activities",
        blank=True,
        null=True,
        verbose_name=_("Checklist Template")
    )
    permit = models.ForeignKey(
        "permits.Permit",
        on_delete=models.SET_NULL,
        related_name="activities",
        verbose_name=_("Permit"),
        null=True,
        blank=True,
    )
    # Activity dates
    generation_date = models.DateField(_("Generation Date"))
    due_date = models.DateField(_("Due Date"))
    start_date = models.DateTimeField(_("Start Date"), blank=True, null=True)
    pause_date = models.DateTimeField(_("Pause Date"), blank=True, null=True)
    resume_date = models.DateTimeField(_("Resume Date"), blank=True, null=True)
    completion_date = models.DateTimeField(_("Completion Date"), blank=True, null=True)
    
    # Status
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=ActivityStatus.choices,
        default=ActivityStatus.PENDING
    )
    
    # Additional information
    comments = models.TextField(_("Comments"), blank=True, null=True)
    time_taken = models.IntegerField(_("Time Taken (minutes)"), blank=True, null=True)
    total_paused_duration = models.IntegerField(_("Total Paused Duration (seconds)"), default=0)
    
    # Movement tracking
    movement_tracking_required = models.BooleanField(
        _("Movement Tracking Required"),
        default=False,
        help_text=_("Indicates if asset movements should be tracked for this activity")
    )
    tracking_type = models.CharField(
        _("Tracking Type"),
        max_length=10,
        choices=TrackingType.choices,
        null=True,
        blank=True,
        help_text=_("Type of tracking to use when movement tracking is enabled")
    )
    vehicle = models.ForeignKey(
        "rfid.Vehicle",
        on_delete=models.SET_NULL,
        related_name="activities",
        verbose_name=_("Vehicle"),
        null=True,
        blank=True
    )
    expected_return_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="expected_return_activities",
        verbose_name=_("Expected Return Location"),
        null=True,
        blank=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Activity")
        verbose_name_plural = _("Activities")
        ordering = ["-due_date"]
        indexes = [
            models.Index(fields=["schedule"], name="idx_activity_schedule"),
            models.Index(fields=["asset"], name="idx_activity_asset"),
            models.Index(fields=["user_group"], name="idx_activity_user_group"),
            models.Index(fields=["assigned_user"], name="idx_activity_assigned_user"),
            models.Index(fields=["status"], name="idx_activity_status"),
            models.Index(fields=["due_date"], name="idx_activity_due_date"),
            models.Index(fields=["is_one_off"], name="idx_activity_one_off"),
        ]

    def __str__(self):
        asset_name = self.asset.asset_name if self.asset else "No Asset"
        activity_type = self.activity_type.name if self.activity_type else "Activity"
        activity_label = "One-Off" if self.is_one_off else f"{self.schedule.name}" if self.schedule else "Activity"
        return f"{activity_type} - {asset_name} - {activity_label} ({self.due_date})"


class ActivityCost(models.Model):
    """
    Model for activity cost entries.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Activity Cost ID")
    )
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="costs",
        verbose_name=_("Activity")
    )
    cost_template_item = models.ForeignKey(
        CostTemplateItem,
        on_delete=models.SET_NULL,
        related_name="activity_costs",
        blank=True,
        null=True,
        verbose_name=_("Cost Template Item")
    )
    label = models.CharField(_("Label"), max_length=100)
    value = models.DecimalField(
        _("Value"),
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_activity_costs",
        blank=True,
        null=True,
        verbose_name=_("Updated By")
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Activity Cost")
        verbose_name_plural = _("Activity Costs")
        ordering = ["activity", "label"]
        indexes = [
            models.Index(fields=["activity"], name="idx_activity_cost_activity"),
        ]

    def __str__(self):
        return f"{self.label} - {self.activity}"


class ActivityChecklist(models.Model):
    """
    Model for activity checklist items.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Activity Checklist ID")
    )
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="checklist_items",
        verbose_name=_("Activity")
    )
    checklist_template_item = models.ForeignKey(
        ChecklistTemplateItem,
        on_delete=models.SET_NULL,
        related_name="activity_checklist_items",
        blank=True,
        null=True,
        verbose_name=_("Checklist Template Item")
    )
    label = models.CharField(_("Label"), max_length=255)
    is_completed = models.BooleanField(_("Completed"), default=False)
    completed_at = models.DateTimeField(_("Completed At"), blank=True, null=True)
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="completed_checklist_items",
        blank=True,
        null=True,
        verbose_name=_("Completed By")
    )
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Activity Checklist Item")
        verbose_name_plural = _("Activity Checklist Items")
        ordering = ["activity", "id"]
        indexes = [
            models.Index(fields=["activity"], name="idx_act_checklist_act"),
        ]

    def __str__(self):
        return f"{self.label} - {self.activity}"


# TODO(attachment-cleanup): ActivityAttachment was removed for the same reason as
# ScheduleAttachment above — Activity already inherits DocumentModelMixin, and
# ActivityDetailSerializer exposes document_ids/documents_detail through that generic system
# instead. No serializer/view/service ever read or wrote this model.


class ActivityStatusHistory(models.Model):
    """
    Model for tracking activity status changes.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("Activity Status History ID")
    )
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="status_history",
        verbose_name=_("Activity")
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=ActivityStatus.choices
    )
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="activity_status_changes",
        blank=True,
        null=True,
        verbose_name=_("Changed By")
    )
    changed_at = models.DateTimeField(_("Changed At"), auto_now_add=True)
    comments = models.TextField(_("Comments"), blank=True, null=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Activity Status History")
        verbose_name_plural = _("Activity Status Histories")
        ordering = ["-changed_at"]
        indexes = [
            models.Index(fields=["activity"], name="idx_act_status_history_act"),
            models.Index(fields=["status"], name="idx_act_status_history_status"),
        ]

    def __str__(self):
        return f"{self.activity} - {self.status} - {self.changed_at}"


# TODO(movement-history-cleanup): ActivityMovementHistory was removed. It tracked Activity
# check-out/check-in/force-complete events (with RFID reader/location attribution) and was
# written from apps/schedule/views.py's force-complete action and from
# apps/rfid/services/live_transfer_details_service.py's RFID check-out/check-in path — both call
# sites had their `ActivityMovementHistory.objects.create(...)` calls removed in the same cleanup,
# leaving the actual check-out/check-in/force-complete business logic (status updates, location
# checks) intact. The read-side API (ActivityMovementHistorySerializer + the movement-history
# list/force-completed endpoints in schedule/views.py) was removed too. `ActivityStatusHistory`
# (above) is untouched and still records Activity status transitions independently.


