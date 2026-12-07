"""
Base class and registry for workflow entity handlers.

Any entity that participates in a workflow (asset transfer, disposal, etc.)
registers a handler by subclassing WorkflowEntityHandler and declaring
`entity_types`. The WorkflowHandlerRegistry then dispatches approval,
rejection, and cancellation events to the correct handler — no if/elif
chains needed anywhere in the codebase.

Usage
-----
# 1. Declare a handler in your app:
class MyEntityApprovalHandler(WorkflowEntityHandler):
    entity_types = ['my_entity', 'bulk_my_entity']

    @classmethod
    def handle_approval(cls, workflow_transaction):
        ...

    @classmethod
    def handle_rejection(cls, workflow_transaction):
        ...

    @classmethod
    def handle_without_wftemplate(cls, entity_instance):
        ...

# 2. Import it in your AppConfig.ready() so __init_subclass__ fires at startup.
# 3. Call WorkflowHandlerRegistry.dispatch_approval(entity_type, wf_transaction)
#    from anywhere — no if/elif needed.
"""

import logging
from abc import ABCMeta, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)


class WorkflowHandlerRegistry:
    """
    Central registry mapping entity_type strings to WorkflowEntityHandler subclasses.

    Handlers self-register via WorkflowEntityHandler.__init_subclass__ (implemented
    through the metaclass) when they declare a non-empty ``entity_types`` list.
    Direct calls to ``register`` are also supported for custom wiring.
    """

    _registry: dict = {}

    @classmethod
    def register(cls, handler_class: type) -> None:
        """Register *handler_class* for every entity_type it declares."""
        for entity_type in handler_class.entity_types:
            if entity_type in cls._registry:
                existing = cls._registry[entity_type].__name__
                logger.warning(
                    "WorkflowHandlerRegistry: entity_type '%s' already registered "
                    "by %s. Overwriting with %s.",
                    entity_type, existing, handler_class.__name__,
                )
            cls._registry[entity_type] = handler_class
            logger.debug(
                "WorkflowHandlerRegistry: registered '%s' → %s",
                entity_type, handler_class.__name__,
            )

    @classmethod
    def get_handler(cls, entity_type: str) -> Optional[type]:
        """Return the handler class for *entity_type*, or ``None`` if not registered."""
        return cls._registry.get(entity_type)

    @classmethod
    def dispatch_approval(cls, entity_type: str, workflow_transaction) -> bool:
        """
        Dispatch an approval event to the registered handler.

        Returns True if a handler was found and invoked, False otherwise.
        """
        handler = cls.get_handler(entity_type)
        if handler is None:
            logger.debug(
                "WorkflowHandlerRegistry: no handler for '%s' (approval) — skipping.",
                entity_type,
            )
            return False
        handler.handle_approval(workflow_transaction)
        return True

    @classmethod
    def dispatch_rejection(cls, entity_type: str, workflow_transaction) -> bool:
        """
        Dispatch a rejection event to the registered handler.

        Returns True if a handler was found and invoked, False otherwise.
        """
        handler = cls.get_handler(entity_type)
        if handler is None:
            logger.debug(
                "WorkflowHandlerRegistry: no handler for '%s' (rejection) — skipping.",
                entity_type,
            )
            return False
        handler.handle_rejection(workflow_transaction)
        return True

    @classmethod
    def dispatch_cancel(cls, entity_type: str, workflow_transaction) -> bool:
        """
        Dispatch a cancellation event to the registered handler.

        Delegates to ``handle_cancel`` which by default falls back to
        ``handle_rejection``.  Returns True if a handler was found and
        invoked, False otherwise.
        """
        handler = cls.get_handler(entity_type)
        if handler is None:
            logger.debug(
                "WorkflowHandlerRegistry: no handler for '%s' (cancel) — skipping.",
                entity_type,
            )
            return False
        handler.handle_cancel(workflow_transaction)
        return True


class _WorkflowEntityHandlerMeta(ABCMeta):
    """
    Metaclass that auto-registers WorkflowEntityHandler subclasses with the
    WorkflowHandlerRegistry when they declare a non-empty ``entity_types`` list.
    """

    def __init__(cls, name, bases, namespace):
        super().__init__(name, bases, namespace)
        # Skip the base class itself (no bases) and any class with empty entity_types.
        if bases and getattr(cls, 'entity_types', None):
            WorkflowHandlerRegistry.register(cls)


class WorkflowEntityHandler(metaclass=_WorkflowEntityHandlerMeta):
    """
    Abstract base class for workflow entity handlers.

    Subclasses MUST declare ``entity_types`` and implement the three abstract
    classmethods.  They MAY override the optional hook methods.

    Class attributes
    ----------------
    entity_types : list[str]
        Entity type strings this handler is responsible for
        (e.g. ``['asset_transfer', 'bulk_asset_transfer']``).
    """

    entity_types: list = []

    # ------------------------------------------------------------------
    # Abstract interface — subclasses must implement
    # ------------------------------------------------------------------

    @classmethod
    @abstractmethod
    def handle_approval(cls, workflow_transaction) -> bool:
        """
        Called when the workflow is fully approved (all levels passed).

        Args:
            workflow_transaction: The completed WorkflowTransaction instance.

        Returns:
            bool: True on success.
        """

    @classmethod
    @abstractmethod
    def handle_rejection(cls, workflow_transaction) -> bool:
        """
        Called when the workflow is rejected at any approval level.

        Args:
            workflow_transaction: The rejected WorkflowTransaction instance.

        Returns:
            bool: True on success.
        """

    @classmethod
    @abstractmethod
    def handle_without_wftemplate(cls, entity_instance) -> bool:
        """
        Called when no matching workflow template exists; the entity action
        should proceed directly without entering a workflow.

        Args:
            entity_instance: The domain model instance (e.g. AssetTransferRequest).

        Returns:
            bool: True on success.
        """

    # ------------------------------------------------------------------
    # Optional hook methods — subclasses may override
    # ------------------------------------------------------------------

    @classmethod
    def handle_cancel(cls, workflow_transaction) -> bool:
        """
        Called when the workflow is cancelled.

        Default: delegates to ``handle_rejection`` so that entity state is
        rolled back the same way as a rejection.  Override if cancellation
        requires different handling.

        Args:
            workflow_transaction: The cancelled WorkflowTransaction instance.

        Returns:
            bool: True on success.
        """
        return cls.handle_rejection(workflow_transaction)

    # ------------------------------------------------------------------
    # Form-data validation — handler-owned convergence point
    # ------------------------------------------------------------------
    #
    # `validate_form_data` is the single entry point invoked from
    # `WorkflowFormDataValidator` at workflow trigger and at every approver
    # edit. The default implementation mirrors the Bulk Upload runner
    # (apps/bulk_uploads/tasks.py): for each entry in
    # `model.get_bu_nested_mappings()`, instantiate the nested model's
    # serializer and run `.is_valid()`; then validate the main payload via
    # the main serializer; aggregate all errors and raise once.
    #
    # Subclasses override only when they need custom logic on top of the
    # default (e.g. UserWorkflowHandler validates `role_ids` and `profile`).

    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the main serializer class for this entity's form_data.

        Optional. If not overridden, the default ``validate_form_data``
        falls back to ``model.get_workflow_serializer_class()`` then
        ``model.get_bu_serializer_class()``.
        """
        return None

    @classmethod
    def get_entity_model_class(cls):
        """
        Return the Django model class for this entity (used on CREATE when
        there's no reference_object). Override on every concrete handler.

        Default: derive from ``get_workflow_serializer_class().Meta.model``.
        """
        serializer_cls = cls.get_workflow_serializer_class()
        if serializer_cls is None:
            return None
        return getattr(getattr(serializer_cls, 'Meta', None), 'model', None)

    @classmethod
    def validate_form_data(
        cls,
        form_data: dict,
        event_type: str,
        reference_object=None,
        user=None,
        context: Optional[dict] = None,
    ) -> None:
        """
        Validate the workflow ``form_data`` against the entity's serializer
        chain. Walks ``model.get_bu_nested_mappings()`` to validate nested
        sub-models (e.g. ``warranties[*]``, ``purchase_info``) before
        validating the main payload.

        Raises:
            rest_framework.exceptions.ValidationError: aggregated errors,
                keyed by field. ``warranties[2].end_date``,
                ``purchase_info.invoice_date``, etc.
        """
        from rest_framework.exceptions import ValidationError as DRFValidationError
        from apps.workflows.enums import EventType

        if event_type == EventType.DELETE:
            return

        model_cls = cls._resolve_model_class(reference_object)
        if model_cls is None:
            logger.info(
                "validate_form_data: no model class for handler %s — skipping validation.",
                cls.__name__,
            )
            return

        ser_context = {'request': None, 'user': user}
        if context:
            ser_context.update(context)

        errors: dict = {}

        # --- nested sub-models (BU mapping convention) ----------------
        # The mapping key suffix `[*]` decides the expected shape of the
        # form_data payload for that sub-model:
        #   "warranties[*]" → o2m → form_data["warranties"] must be a list
        #   "purchase_info" → o2o → form_data["purchase_info"] must be a dict
        # Nothing else (length, type, presence) influences the dispatch.
        nested_mappings = cls._get_nested_mappings(model_cls)
        for key, nested_model_cls in nested_mappings.items():
            is_many = key.endswith('[*]')
            data_key = key[:-3] if is_many else key

            nested_data = form_data.get(data_key)
            # Treat absent / null / empty as "not provided" — matches the BU
            # runner (apps/bulk_uploads/tasks.py:579). If the main serializer
            # requires the FK, it will surface that error itself.
            if not nested_data:
                continue

            nested_serializer_cls = cls._resolve_serializer_for_model(nested_model_cls)
            if nested_serializer_cls is None:
                continue

            if is_many:
                # `[*]` → expect list[dict]. Anything else is a payload bug.
                if not isinstance(nested_data, list):
                    errors[data_key] = [
                        f"Expected a list of objects for o2m field '{data_key}'."
                    ]
                    continue
                item_errors = {}
                for idx, item in enumerate(nested_data):
                    if not isinstance(item, dict):
                        item_errors[idx] = ["Expected an object."]
                        continue
                    ser = nested_serializer_cls(data=item, context=ser_context)
                    if not ser.is_valid():
                        item_errors[idx] = ser.errors
                if item_errors:
                    errors[data_key] = item_errors
            else:
                # no `[*]` → expect dict. Anything else is a payload bug.
                if not isinstance(nested_data, dict):
                    errors[data_key] = [
                        f"Expected an object for o2o field '{data_key}'."
                    ]
                    continue
                ser = nested_serializer_cls(data=nested_data, context=ser_context)
                if not ser.is_valid():
                    errors[data_key] = ser.errors

        # --- main entity serializer -----------------------------------
        main_serializer_cls = cls._resolve_serializer_for_model(model_cls)
        if main_serializer_cls is not None:
            if event_type == EventType.UPDATE and reference_object is not None:
                main_ser = main_serializer_cls(
                    instance=reference_object,
                    data=form_data,
                    partial=False,
                    context=ser_context,
                )
            else:
                main_ser = main_serializer_cls(
                    data=form_data,
                    partial=False,
                    context=ser_context,
                )
            if not main_ser.is_valid():
                for field, msgs in main_ser.errors.items():
                    # Don't clobber nested errors keyed by the same name.
                    errors.setdefault(field, msgs)

        if errors:
            raise DRFValidationError(errors)

    # ------------------------------------------------------------------
    # Resolution helpers — used by validate_form_data
    # ------------------------------------------------------------------

    @classmethod
    def _resolve_model_class(cls, reference_object):
        """Pick the model class for *reference_object* (UPDATE) or *cls* (CREATE)."""
        if reference_object is not None:
            return type(reference_object)
        return cls.get_entity_model_class()

    @classmethod
    def _get_nested_mappings(cls, model_cls) -> dict:
        """Return ``model.get_bu_nested_mappings()`` or ``{}`` on any failure."""
        getter = getattr(model_cls, 'get_bu_nested_mappings', None)
        if not callable(getter):
            return {}
        try:
            return getter() or {}
        except Exception as e:  # noqa: BLE001
            logger.warning(
                "validate_form_data: %s.get_bu_nested_mappings() raised %s — skipping nested checks.",
                model_cls.__name__, e,
            )
            return {}

    @classmethod
    def _resolve_serializer_for_model(cls, model_cls):
        """
        Prefer the workflow serializer (workflow-specific shape) and fall
        back to the BU serializer. Returning ``None`` skips that model.
        """
        for attr in ('get_workflow_serializer_class', 'get_bu_serializer_class'):
            getter = getattr(model_cls, attr, None)
            if not callable(getter):
                continue
            try:
                ser_cls = getter()
            except Exception as e:  # noqa: BLE001
                logger.warning(
                    "validate_form_data: %s.%s() raised %s — trying next.",
                    model_cls.__name__, attr, e,
                )
                continue
            if ser_cls is not None:
                return ser_cls
        return None

    @staticmethod
    def _validated_save(serializer, **save_kwargs):
        """
        Defensive ``is_valid + save`` for sub-serializers invoked from
        ``handle_approval``. The form_data was already validated at trigger
        and at every approver edit, so this should never fail. If it does,
        that's a bug in the validator (or external interference): log it as
        ERROR and re-raise so the bug is loud, not silent.
        """
        from rest_framework.exceptions import ValidationError as DRFValidationError

        if not serializer.is_valid():
            logger.error(
                "BUG: workflow validator missed errors at approval time. "
                "serializer=%s errors=%s",
                type(serializer).__name__, serializer.errors,
            )
            raise DRFValidationError(serializer.errors)
        return serializer.save(**save_kwargs)

    @classmethod
    def on_workflow_triggered(cls, entity_instance, trigger_result: dict) -> None:
        """
        Hook called after a workflow has been successfully triggered.

        Override to update the entity instance after the workflow transaction
        is created — e.g. set its ``workflow_instance`` FK, change its status
        to PENDING, etc.

        Args:
            entity_instance: The domain model instance.
            trigger_result: The dict returned by WorkflowTriggerService.trigger_workflow.
        """

    @classmethod
    def trigger_and_handle(cls, entity_instance, form_data: dict, user, event_type: str) -> dict:
        """
        Centralised trigger + no-template fallback flow.

        Steps:
        1. Calls ``WorkflowTriggerService.trigger_workflow``.
        2. On success — calls ``on_workflow_triggered`` then returns the
           trigger result (with ``'triggered': True`` added).
        3. If no matching template — calls ``handle_without_wftemplate``
           and returns ``{'triggered': False, 'no_template': True}``.

        Args:
            entity_instance: The domain model instance.
            form_data:        Serialized form payload.
            user:             The requesting user.
            event_type:       EventType string (e.g. ``'create'``, ``'update'``).

        Returns:
            dict with at minimum a ``'triggered'`` key.
        """
        from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

        entity_type = cls.entity_types[0] if cls.entity_types else ""

        result = WorkflowTriggerService.trigger_workflow(
            entity_type=entity_type,
            event_type=event_type,
            form_data=form_data,
            user=user,
            reference_object=entity_instance,
        )

        if result.get('success'):
            cls.on_workflow_triggered(entity_instance, result)
            return {**result, 'triggered': True}

        logger.info(
            "No workflow template matched for %s/%s — proceeding without workflow.",
            entity_type, event_type,
        )
        cls.handle_without_wftemplate(entity_instance)
        return {'triggered': False, 'no_template': True}
