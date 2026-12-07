"""
Service layer for workflow field discovery, type resolution, and operator validation.

Provides utilities for resolving entity-field mappings, determining field types,
and returning the set of valid comparison operators for use in workflow conditions.
"""

import logging
from django.utils.translation import gettext_lazy as _

from apps.workflows.condition_config import FieldType
from apps.workflows.enums import EntityType, ConditionOperator

logger = logging.getLogger(__name__)


class FieldService:
    """
    Stateless service for workflow field introspection.

    Centralises three concerns:
    - Mapping ``EntityType`` values to their corresponding Django model classes
      (``ENTITY_CLASS_MAPPING``).
    - Declaring the ``FieldType`` → allowed ``ConditionOperator`` list used when
      building and validating workflow conditions (``FIELD_TYPE_OPERATORS``).

    All public methods are class-methods; the class is never instantiated.

    Notes:
        Entities whose ``EntityType`` enum value has not yet been created
        (supplier, department, site, asset_category) are mapped by plain
        string keys and are not exposed through workflow condition endpoints.
    """
    from apps.assets.categories.models import AssetCategory
    from apps.assets.models import Asset
    from apps.master.models import Location, User, Site
    from apps.company.models import Department
    from apps.suppliers.models import Supplier
    from apps.users.models import User
    from apps.assets.transfers.models import AssetTransferRequest
    from apps.assets.disposals.models import AssetDisposalRequest


    ENTITY_CLASS_MAPPING = {
        EntityType.LOCATION: Location,
        EntityType.ASSET: Asset,
        EntityType.USER: User,
        EntityType.ASSET_DISPOSAL: AssetDisposalRequest,
        EntityType.ASSET_TRANSFER: AssetTransferRequest,
        'supplier': Supplier,                   # Currently not included in workflow so enum is not created for it 
        'department': Department,               # Currently not included in workflow so enum is not created for it
        'site': Site,                           # Currently not included in workflow so enum is not created for it  
        'asset_category': AssetCategory,        # Currently not included in workflow so enum is not created for it
    }

    # Define valid operators for each field type
    FIELD_TYPE_OPERATORS = {
        FieldType.DROPDOWN: [
            ConditionOperator.EQUALS,
            ConditionOperator.NOT_EQUALS,
            ConditionOperator.IN,
            ConditionOperator.NOT_IN,
        ],
        FieldType.MULTI_DROPDOWN: [
            ConditionOperator.IN,
            ConditionOperator.NOT_IN,
        ],
        FieldType.TEXT: [
            ConditionOperator.EQUALS,
            ConditionOperator.NOT_EQUALS,
            ConditionOperator.CONTAINS,
            ConditionOperator.STARTS_WITH,
            ConditionOperator.ENDS_WITH,
            ConditionOperator.IS_EMPTY,
            ConditionOperator.IS_NOT_EMPTY,
        ],
        FieldType.NUMBER: [
            ConditionOperator.EQUALS,
            ConditionOperator.NOT_EQUALS,
            ConditionOperator.GREATER_THAN,
            ConditionOperator.LESS_THAN,
            ConditionOperator.GREATER_THAN_OR_EQUALS,
            ConditionOperator.LESS_THAN_OR_EQUALS,
        ],
        FieldType.DATE: [
            ConditionOperator.EQUALS,
            ConditionOperator.NOT_EQUALS,
            ConditionOperator.GREATER_THAN,
            ConditionOperator.LESS_THAN,
            ConditionOperator.GREATER_THAN_OR_EQUALS,
            ConditionOperator.LESS_THAN_OR_EQUALS,
        ],
        FieldType.BOOLEAN: [
            ConditionOperator.EQUALS,
        ],
    }
    
    
    @classmethod
    def get_entity_model(cls, entity_type):
        """
        Return the Django model class associated with the given entity type.

        Args:
            entity_type (EntityType | str): An ``EntityType`` enum member or a
                plain string key (e.g. ``'supplier'``, ``'department'``).

        Returns:
            type | None: The model class, or ``None`` if the entity type is not
                registered in ``ENTITY_CLASS_MAPPING``.
        """
        return cls.ENTITY_CLASS_MAPPING.get(entity_type)
    
    @classmethod
    def get_fields_for_entity_type(cls, entity_type=None):
        """
        Return all workflow-eligible fields for the given entity type, grouped
        by field type.

        Field metadata is sourced from the model's ``get_workflow_field_mappings()``
        class method, which must return a ``{field_name: FieldType}`` dict.
        Each field is represented as ``{"name": str, "label": str}`` where
        ``label`` is the human-readable Title Case version of the field name.

        Args:
            entity_type (EntityType | str | None): The entity type to look up.
                Returns an empty dict when ``None``.

        Returns:
            dict: A mapping of field-type strings to lists of field info dicts::

                {
                    "dropdown": [{"name": "location", "label": "Location"}, ...],
                    "text":     [{"name": "asset_name", "label": "Asset Name"}, ...],
                    "number":   [...],
                    "date":     [...],
                    "boolean":  [...],
                }

            Returns ``{}`` when the entity type is unrecognised or has no
            field mappings.

        Raises:
            Exception: Re-raises any unexpected error after logging it.
        """
        try:

            def group_fields(field_mappings):
                fields_by_type = {
                    'dropdown': [],
                    'multi_dropdown': [],
                    'text': [],
                    'number': [],
                    'date': [],
                    'boolean': [],
                }

                for field_name, field_type in field_mappings.items():

                    field_info = {
                        "name": field_name,
                        "label": cls._get_field_label(field_name),
                    }

                    if field_type == FieldType.DROPDOWN:
                        fields_by_type["dropdown"].append(field_info)

                    elif field_type == FieldType.MULTI_DROPDOWN:
                        fields_by_type["multi_dropdown"].append(field_info)

                    elif field_type == FieldType.TEXT:
                        fields_by_type["text"].append(field_info)

                    elif field_type == FieldType.NUMBER:
                        fields_by_type["number"].append(field_info)

                    elif field_type == FieldType.DATE:
                        fields_by_type["date"].append(field_info)

                    elif field_type == FieldType.BOOLEAN:
                        fields_by_type["boolean"].append(field_info)

                return fields_by_type

            if not entity_type:
                return {}

            model_cls = cls.ENTITY_CLASS_MAPPING.get(entity_type)

            if not model_cls:
                logger.warning(f"No model mapping found for entity type: {entity_type}")
                return {}

            field_mappings = model_cls.get_workflow_field_mappings()

            if not field_mappings:
                logger.warning(f"No fields found for entity type: {entity_type}")
                return {}

            return group_fields(field_mappings)

        except Exception as e:
            logger.exception(
                f"Error getting fields for entity type {entity_type}: {str(e)}"
            )
            raise
    
    @classmethod
    def get_field_type(cls, entity_type, field_name):
        """
        Return the ``FieldType`` for a named field on the given entity.

        Args:
            entity_type (str): The entity type key (e.g. ``'asset'``,
                ``'user'``).
            field_name (str): The field name as it appears in the model (e.g. ``'purchase_date'``, ``'email'``).

        Returns:
            FieldType | None: The matching ``FieldType`` enum member, or
                ``None`` if the entity type or field name is not found.
        """

        if not entity_type:
                return None

        model_cls = cls.ENTITY_CLASS_MAPPING.get(entity_type)

        if not model_cls:
            logger.warning(f"No model mapping found for entity type: {entity_type}")
            return None

        field_mappings = model_cls.get_workflow_field_mappings()

        if not field_mappings:
            logger.warning(f"No fields found for entity type: {entity_type}")
            return None
        
        field_type = field_mappings.get(field_name)
        
        return field_type
    
    @classmethod
    def get_templates_using_field(cls, model_class, field_name):
        """
        Return the sorted names of the workflow templates (not deleted) for the
        entity type(s) of ``model_class`` that use ``field_name`` in a condition,
        an approval level condition or an approval level's modifiable fields.

        Args:
            model_class (type): The entity model, e.g. ``Asset``.
            field_name (str): The workflow field name, e.g. ``"description"``
                or ``"purchase_info.invoice_number"``.

        Returns:
            list[str]: Template names; empty when the field is not used or the
                model is not a workflow entity.
        """
        from django.db.models import Q
        from apps.workflows.models import WorkflowTemplate

        entity_types = [
            entity_type
            for entity_type, entity_model in cls.ENTITY_CLASS_MAPPING.items()
            if entity_model is model_class
        ]
        if not entity_types:
            return []

        names = (
            WorkflowTemplate.objects
            .filter(entity_type__in=entity_types, is_deleted=False)
            .filter(
                Q(conditions__field_name=field_name)
                | Q(approval_levels__conditional_field=field_name)
                | Q(approval_levels__modifiable_fields__contains=[field_name])
            )
            .values_list("name", flat=True)
        )
        return sorted(set(names))

    @classmethod
    def get_valid_operators(cls, field_type: str):
        """
        Return the list of ``ConditionOperator`` values permitted for the given
        field type.

        The allowed operators are defined in ``FIELD_TYPE_OPERATORS``.  For
        example, ``FieldType.BOOLEAN`` only supports ``EQUALS``, while
        ``FieldType.TEXT`` supports string-specific operators such as
        ``CONTAINS``, ``STARTS_WITH``, and ``ENDS_WITH``.

        Args:
            field_type (FieldType | str): The field type to look up.

        Returns:
            list[ConditionOperator]: Allowed operators for the field type, or an
                empty list when ``field_type`` is falsy or unrecognised.
        """

        if not field_type:
            logger.warning("Field type is required to get valid operators")
            return []

        return cls.FIELD_TYPE_OPERATORS.get(field_type, [])
    
    @classmethod
    def _get_field_label(cls, field_name):
        """
        Convert a ``snake_case`` field name into a human-readable Title Case
        label.

        For example, ``"purchase_date"`` becomes ``"Purchase Date"`` and
        ``"acc_depreciation"`` becomes ``"Acc Depreciation"``.
        Replaces "." with " > " and removes "[*]".

        Args:
            field_name (str): The snake_case field name.

        Returns:
            str: The formatted Title Case label.
        """
        # Remove [*] if present
        field_name = field_name.replace('[*]', '')
        # Replace . with > and capitalize each segment
        parts = field_name.split('.')
        capitalized_parts = [' '.join(word.capitalize() for word in part.split('_')) for part in parts]
        return ' > '.join(capitalized_parts)
