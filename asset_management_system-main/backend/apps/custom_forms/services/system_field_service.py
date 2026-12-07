"""
Service functions for SystemFieldVisibility consistency maintenance.

Public API
----------
sync_code_enforced_mandatory_fields()
    Ensure every existing SystemFieldVisibility record whose field is
    declared mandatory in code has ``is_mandatory=True`` in the database.

    This is intentionally a one-way enforcement: if code says a field is
    mandatory, the DB record is forced to True.  If code says False the DB
    value is left alone because the user may have configured it differently
    via the PATCH endpoint.

    Returns a dict with ``{"updated": int, "errors": list[str]}``.
"""
import logging

from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

logger = logging.getLogger(__name__)


def sync_code_enforced_mandatory_fields() -> dict:
    """
    Collect all (content_type_id, slug) pairs that code declares as mandatory,
    then issue a single bulk UPDATE via OR-combined Q objects.

    ``is_hidden`` is never touched — that is always user-configurable.
    """
    from apps.custom_forms.models import SystemFieldVisibility

    errors = []
    # Build {content_type_id: {slug, ...}} for all code-enforced mandatory fields.
    mandatory_pairs: dict[int, set[str]] = {}

    for ct in ContentType.objects.all():
        model_class = ct.model_class()
        if model_class is None:
            continue
        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            continue
        if not getattr(model_class, "SYSTEM_FIELD_DEFINITIONS", None):
            continue
        if not hasattr(model_class, "get_system_fields"):
            continue

        try:
            field_defs = model_class.get_system_fields()
        except Exception as exc:
            msg = f"Could not get system fields for {ct}: {exc}"
            logger.warning(msg)
            errors.append(msg)
            continue

        mandatory_slugs = {
            slug
            for slug, field_def in field_defs.items()
            if field_def.get("is_mandatory", False)
        }
        if mandatory_slugs:
            mandatory_pairs[ct.id] = mandatory_slugs

    if not mandatory_pairs:
        return {"updated": 0, "errors": errors}

    # Build a single composite filter: (ct=A AND slug__in=[...]) OR (ct=B AND slug__in=[...]) ...
    combined = Q()
    for ct_id, slugs in mandatory_pairs.items():
        combined |= Q(content_type_id=ct_id, slug__in=slugs)

    updated = SystemFieldVisibility.objects.filter(combined).filter(
        Q(is_mandatory=False) | Q(is_hidden=True)
    ).update(is_mandatory=True, is_hidden=False)

    logger.info(
        "sync_code_enforced_mandatory_fields: %d record(s) updated across %d content type(s)",
        updated,
        len(mandatory_pairs),
    )

    return {"updated": updated, "errors": errors}


def reset_code_non_mandatory_fields() -> dict:
    """
    For every SystemFieldVisibility record whose field is declared
    is_mandatory=False in code, force the DB record to is_mandatory=False.

    Mirrors sync_code_enforced_mandatory_fields() in the opposite direction.
    is_hidden is never touched — visibility remains user-configurable.

    Returns {"updated": int, "errors": list[str]}.
    """
    from apps.custom_forms.models import SystemFieldVisibility

    errors = []
    non_mandatory_pairs: dict[int, set[str]] = {}

    for ct in ContentType.objects.all():
        model_class = ct.model_class()
        if model_class is None:
            continue
        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            continue
        if not hasattr(model_class, "get_system_fields"):
            continue

        try:
            field_defs = model_class.get_system_fields()
        except Exception as exc:
            msg = f"Could not get system fields for {ct}: {exc}"
            logger.warning(msg)
            errors.append(msg)
            continue

        non_mandatory_slugs = {
            slug
            for slug, field_def in field_defs.items()
            if not field_def.get("is_mandatory", False)
        }
        if non_mandatory_slugs:
            non_mandatory_pairs[ct.id] = non_mandatory_slugs

    if not non_mandatory_pairs:
        return {"updated": 0, "errors": errors}

    combined = Q()
    for ct_id, slugs in non_mandatory_pairs.items():
        combined |= Q(content_type_id=ct_id, slug__in=slugs)

    updated = SystemFieldVisibility.objects.filter(combined).filter(
        is_mandatory=True
    ).update(is_mandatory=False)

    logger.info(
        "reset_code_non_mandatory_fields: %d record(s) updated across %d content type(s)",
        updated,
        len(non_mandatory_pairs),
    )

    return {"updated": updated, "errors": errors}


def create_system_field_visibility_for_all_models() -> dict:
    """
    Pre-create SystemFieldVisibility records for every model in
    CUSTOMFORMS_ENTITY_MAPPING that declares SYSTEM_FIELD_DEFINITIONS.
    Safe to run repeatedly — uses get_or_create, so existing records are untouched.
    Returns {"created": int, "skipped": int, "errors": list[str]}.
    """
    from apps.custom_forms.models import CUSTOMFORMS_ENTITY_MAPPING, SystemFieldVisibility
    from django.contrib.contenttypes.models import ContentType

    created = 0
    skipped = 0
    errors = []

    for _entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            logger.debug("Skipping %s: CUSTOM_FIELD_ENABLED=False", model_class.__name__)   
            continue
        
        # Basically even if SYSTEM_FIELD_DEFINITIONS is empty / not defined, model_class falls back to the default implementation of get_system_fields()
        # if not getattr(model_class, "SYSTEM_FIELD_DEFINITIONS", None):
        #     logger.debug("Skipping %s: no SYSTEM_FIELD_DEFINITIONS", model_class.__name__)
        #     continue

        if not hasattr(model_class, "get_system_fields"):
            logger.warning("ContentType %s has no get_system_fields method", model_class.__name__)
            continue

        try:
            content_type = ContentType.objects.get_for_model(model_class)
            field_defs = model_class.get_system_fields()
        except Exception as exc:
            msg = f"Could not get system fields for {model_class.__name__}: {exc}"
            logger.warning(msg)
            errors.append(msg)
            continue

        logger.info("Processing ContentType %s with %d system fields", model_class.__name__, len(field_defs))

        for slug, field_def in field_defs.items():
            try:
                _, was_created = SystemFieldVisibility.objects.get_or_create(
                    content_type=content_type,
                    slug=slug,
                    defaults={
                        "is_hidden": field_def.get("is_hidden", False),
                        "is_mandatory": field_def.get("is_mandatory", False),
                    },
                )
                if was_created:
                    created += 1
                else:
                    skipped += 1
            except Exception as exc:
                msg = f"Error creating SystemFieldVisibility for {model_class.__name__}.{slug}: {exc}"
                logger.warning(msg)
                errors.append(msg)

    logger.info(
        "create_system_field_visibility_for_all_models: %d created, %d skipped, %d error(s)",
        created,
        skipped,
        len(errors),
    )
    return {"created": created, "skipped": skipped, "errors": errors}


def report_workflows_using_hidden_system_fields() -> dict:
    """
    Report — but do NOT change — the workflow templates (not deleted) that still
    use a system field which is hidden in Custom Forms › Standard Fields.

    Hiding a field that a workflow uses is blocked (SystemFieldVisibilitySerializer),
    but a field may have been hidden before that check existed. A hidden field is
    no longer a workflow field, so a condition / approval level condition on it
    never matches (the template or level silently stops applying) and approvers
    can no longer modify it. Removing the reference would make the workflow apply
    more broadly instead, and showing the field again is a Custom Forms choice:
    either way it changes approval routing, so the workflow owner has to decide.

    Returns {"to_review": list[str], "errors": list[str]}.
    """
    from apps.workflows.models import ApprovalLevel, WorkflowCondition
    from apps.workflows.services.field_service import FieldService

    result = {"to_review": [], "errors": []}

    for entity_type, model_class in FieldService.ENTITY_CLASS_MAPPING.items():
        if not hasattr(model_class, "get_hidden_system_field_slugs"):
            continue

        try:
            hidden = model_class.get_hidden_system_field_slugs()
            if not hidden:
                continue

            in_entity_workflows = {
                "workflow_template__entity_type": entity_type,
                "workflow_template__is_deleted": False,
            }

            conditions = WorkflowCondition.objects.filter(
                field_name__in=hidden, **in_entity_workflows
            ).select_related("workflow_template")
            for condition in conditions:
                result["to_review"].append(
                    f"Workflow template '{condition.workflow_template.name}' "
                    f"({condition.workflow_template_id}): condition on hidden field '{condition.field_name}'"
                )

            in_use = Q(conditional_field__in=hidden)
            for slug in hidden:
                in_use |= Q(modifiable_fields__contains=[slug])

            levels = ApprovalLevel.objects.filter(in_use, **in_entity_workflows).select_related("workflow_template")
            for level in levels:
                template = f"Workflow template '{level.workflow_template.name}' ({level.workflow_template_id})"
                if level.conditional_field in hidden:
                    result["to_review"].append(
                        f"{template}: approval level {level.id} conditional on hidden field '{level.conditional_field}'"
                    )
                modifiable = level.modifiable_fields if isinstance(level.modifiable_fields, list) else []
                modifiable_hidden = sorted(hidden.intersection(modifiable))
                if modifiable_hidden:
                    result["to_review"].append(
                        f"{template}: approval level {level.id} lets approvers modify hidden field(s) "
                        f"{', '.join(modifiable_hidden)}"
                    )

        except Exception as exc:
            msg = f"Could not check workflows for hidden {model_class.__name__} fields: {exc}"
            logger.warning(msg)
            result["errors"].append(msg)

    for item in result["to_review"]:
        logger.warning("Needs review — workflow uses a hidden system field: %s", item)

    logger.info(
        "report_workflows_using_hidden_system_fields: %d reference(s) to review, %d error(s)",
        len(result["to_review"]),
        len(result["errors"]),
    )
    return result
