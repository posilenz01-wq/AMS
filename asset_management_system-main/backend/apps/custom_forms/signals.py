import logging

from django.db.models import F
from django.db.models.signals import pre_delete, post_delete, pre_save
from django.dispatch import receiver
from apps.custom_forms.models import CustomFieldDefinition, CustomSection, ListMasterOption

logger = logging.getLogger(__name__)


@receiver(post_delete, sender=CustomFieldDefinition)
def custom_field_definition_post_delete(sender, instance, **kwargs):
    """
    Side effects when a CustomFieldDefinition is deleted:

    1. Dashboard charts referencing this field should display:
       "Underlying Data may have been deleted."
       The chart layer resolves this by checking whether the stored field_id
       still exists. This signal logs the deletion for observability.

    2. Workflow conditions that reference this field's slug are deleted
       to prevent stale/invalid conditions from remaining in the system.
    """
    logger.info(
        "CustomFieldDefinition deleted: id=%s label='%s' slug='%s' field_type=%s section_id=%s",
        instance.id,
        instance.label,
        instance.slug,
        instance.field_type,
        instance.section_id,
    )
    # TODO: call dashboard chart service to flag stale charts

    # Cascade-delete WorkflowConditions that reference this custom field's slug.
    from apps.workflows.models import WorkflowCondition
    deleted_count, _ = WorkflowCondition.objects.filter(
        field_name=f"custom_fields.{instance.slug}",
    ).delete()
    if deleted_count:
        logger.info(
            "Deleted %d WorkflowCondition(s) referencing deleted custom field slug='%s'",
            deleted_count,
            instance.slug,
        )

    # Collapse the order gap left by this field within its section.
    _collapse_order(
        CustomFieldDefinition.objects.filter(section_id=instance.section_id),
        instance.order,
    )


@receiver(pre_delete, sender=ListMasterOption)
def list_master_option_pre_delete(sender, instance, **kwargs):
    """
    Guard: block deletion of a ListMasterOption while its UUID is still
    referenced in any target model's custom_field_data JSONField.

    Options are hard-deleted (no soft-delete). This signal is the single
    enforcement point — deletion must only proceed once all references are
    resolved.

    HOW TO IMPLEMENT THE REFERENCE SCAN
    ------------------------------------
    For every model that uses CustomFieldModelMixin (i.e. has a
    ``custom_field_data`` JSONField), query for records where that JSON
    contains the option UUID and raise ``ProtectedError`` if any exist.

    Example (repeat for each target model once it adopts the mixin):

        from django.db.models import Q
        from django.db.models.deletion import ProtectedError
        from apps.assets.models import Asset          # example target model

        option_id = str(instance.id)

        # Single-select: stored as a bare UUID string
        # Multi-select:  stored as a list of UUID strings
        # Both cases are caught by a containment check on the JSON value.
        if Asset.objects.filter(
            company_id=instance.company_id,
            custom_field_data__values__contains=option_id,   # adjust per DB/ORM support
        ).exists():
            raise ProtectedError(
                f"ListMasterOption '{instance.label}' (id={instance.id}) is still "
                "referenced by one or more Asset records and cannot be deleted.",
                {instance},
            )

    TODO: uncomment and extend the scan below once each target model is ready.
    """
    # ------------------------------------------------------------------ #
    # PLACEHOLDER — add one block per target model that uses the mixin.   #
    # ------------------------------------------------------------------ #
    # from django.db.models.deletion import ProtectedError
    # option_id = str(instance.id)
    #
    # from apps.assets.models import Asset
    # if Asset.objects.filter(company_id=instance.company_id, ...).exists():
    #     raise ProtectedError("...", {instance})
    #
    # from apps.assets.models import AssetTransferRequest
    # ...
    # from apps.assets.models import AssetDisposalRequest
    # ...
    # from apps.audits.models import AuditRequest
    # ...
    pass


# ---------------------------------------------------------------------------
# Auto-shift ordering on create / update
# ---------------------------------------------------------------------------

def _collapse_order(queryset, deleted_order):
    """
    Close the gap left by a deleted item.
    Shift every sibling whose order is above the deleted slot down by 1.
    Uses queryset.update() — no further signals triggered.
    """
    queryset.filter(order__gt=deleted_order).update(order=F("order") - 1)


def _shift_order(queryset, new_order, old_order=None):
    """
    Adjust sibling ``order`` values so the slot at ``new_order`` is free.

    - CREATE (old_order is None): shift every sibling with order >= new_order up by 1.
    - UPDATE (old_order provided):
        moving up  (new < old): shift siblings in [new_order, old_order) up by 1.
        moving down (new > old): shift siblings in (old_order, new_order] down by 1.

    Uses ``queryset.update()`` so no further signals are triggered.
    """
    if old_order is None:
        # CREATE: make room at new_order
        queryset.filter(order__gte=new_order).update(order=F("order") + 1)
    elif new_order < old_order:
        # Moving up: push intermediate items down one slot
        queryset.filter(order__gte=new_order, order__lt=old_order).update(order=F("order") + 1)
    elif new_order > old_order:
        # Moving down: pull intermediate items up one slot
        queryset.filter(order__gt=old_order, order__lte=new_order).update(order=F("order") - 1)
    # new_order == old_order → no-op


@receiver(post_delete, sender=ListMasterOption)
def list_master_option_post_delete(sender, instance, **kwargs):
    """Collapse the order gap left by the deleted option within its list master."""
    _collapse_order(
        ListMasterOption.objects.filter(list_master_id=instance.list_master_id),
        instance.order,
    )


@receiver(pre_save, sender=CustomSection)
def custom_section_pre_save(sender, instance, **kwargs):
    new_order = instance.order
    siblings = CustomSection.objects.filter(content_type=instance.content_type)

    if instance.pk:
        try:
            old_order = CustomSection.objects.values_list("order", flat=True).get(pk=instance.pk)
        except CustomSection.DoesNotExist:
            old_order = None
        _shift_order(siblings.exclude(pk=instance.pk), new_order, old_order)
    else:
        _shift_order(siblings, new_order)


@receiver(pre_save, sender=CustomFieldDefinition)
def custom_field_definition_pre_save(sender, instance, **kwargs):
    new_order = instance.order
    siblings = CustomFieldDefinition.objects.filter(section=instance.section)

    if instance.pk:
        try:
            old_order = CustomFieldDefinition.objects.values_list("order", flat=True).get(pk=instance.pk)
        except CustomFieldDefinition.DoesNotExist:
            old_order = None
        _shift_order(siblings.exclude(pk=instance.pk), new_order, old_order)
    else:
        _shift_order(siblings, new_order)


@receiver(pre_save, sender=ListMasterOption)
def list_master_option_pre_save(sender, instance, **kwargs):
    new_order = instance.order
    siblings = ListMasterOption.objects.filter(list_master=instance.list_master)

    if instance.pk:
        try:
            old_order = ListMasterOption.objects.values_list("order", flat=True).get(pk=instance.pk)
        except ListMasterOption.DoesNotExist:
            old_order = None
        _shift_order(siblings.exclude(pk=instance.pk), new_order, old_order)
    else:
        _shift_order(siblings, new_order)
