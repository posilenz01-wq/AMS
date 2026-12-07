"""
Serializers for the workflows app.
"""

import json
from rest_framework import serializers
from django.db import models, transaction, IntegrityError
from .models import WorkflowTemplate, WorkflowRoleAssignment, WorkflowCondition, ConditionOperator, ApprovalLevel
from apps.workflows.enums import ApprovalMode
from apps.users.models import Role
from apps.users.serializers import UserDropDownSerializer
from apps.workflows.services.field_service import FieldService
from apps.core.services.uuid_resolver import uuid_resolver 


class WorkflowTemplateSerializer(serializers.ModelSerializer):
    """
    Serializer for the WorkflowTemplate model.
    """
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    updated_by_detail = UserDropDownSerializer(source='updated_by', read_only=True)
    
    class Meta:
        model = WorkflowTemplate
        fields = '__all__'
        
    
    def validate_entity_type(self, value):
        """
        Validate entity_type value.
        """
        from apps.workflows.enums import EntityType

        if not value:
            raise serializers.ValidationError("Entity type is required.")

        if value and value not in EntityType.values:
            raise serializers.ValidationError("Entity type must be one of: " + ", ".join([e.value for e in EntityType]))

        return value

    def validate_event_type(self, value):
        """
        Validate that event_type is valid.
        """
        from apps.workflows.enums import EventType
        
        if not value:
            raise serializers.ValidationError("Event Type is required")

        if value and value not in EventType.values:
            raise serializers.ValidationError(f"Invalid event_type. Must be one of: {', '.join([e.value for e in EventType])}")    

        return value

    def create(self, validated_data):
        """
        Create a new workflow template with conditions.
        
        Args:
            validated_data: The validated data.
            
        Returns:
            WorkflowTemplate: The created workflow template.
        """
        # Extract conditions from initial_data
        conditions_data = self.initial_data.get('conditions', [])

        # Get the user from the request if available
        if 'request' in self.context and hasattr(self.context['request'], 'user'):
            user = self.context['request'].user
            if user and user.is_authenticated:
                validated_data['created_by'] = user
        
        # Create the workflow template
        workflow_template = super().create(validated_data)

        # Create conditions if provided
        if conditions_data:
            self._create_conditions(workflow_template, conditions_data)

        return workflow_template

    def _create_conditions(self, workflow_template, conditions_data):
        """
        Create workflow conditions for the template.

        Args:
            workflow_template: The workflow template instance.
            conditions_data: List of condition data.
        """
        for condition_data in conditions_data:
            raw_value = condition_data.get('value', '')
            field_value = condition_data.get('field_value')

            # For list values (IN / NOT_IN), mirror the array in the legacy value column
            # as JSON text (WorkflowCondition.save() fills field_value from it if absent).
            if isinstance(field_value, list):
                stored_value = json.dumps(field_value)
            elif isinstance(raw_value, list):
                stored_value = json.dumps(raw_value)
            else:
                stored_value = str(raw_value)
            
            WorkflowCondition.objects.create(
                workflow_template=workflow_template,
                field_name=condition_data.get('field_name'),
                operator=condition_data.get('operator'),
                value=stored_value,
                field_value=field_value,
            )
    
    def validate(self, data):
        """
        Validate that there are no duplicate workflows for the same entity and event type combination
        and validate priority values.
        
        Args:
            data: The data to validate.
            
        Returns:
            dict: The validated data.
            
        Raises:
            serializers.ValidationError: If validation fails.
        """
        # Validate priority value
        priority = data.get('priority')
        if priority is not None:
            from .enums import WorkflowPriority
            valid_choices = [choice[0] for choice in WorkflowPriority.choices]
            
            # Handle string priority values (convert to int if valid)
            if isinstance(priority, str) and priority.isdigit():
                priority = int(priority)
                data['priority'] = priority
            
            # Ensure priority is a valid integer choice
            if not isinstance(priority, int) or priority not in valid_choices:
                raise serializers.ValidationError({
                    'priority': f"Priority must be one of: {', '.join(map(str, valid_choices))}"
                })
        
        # Validate duplicate workflows
        event_type = data.get('event_type')
        entity_type = data.get('entity_type')

        # Check if this is an update operation
        instance = self.instance
        if instance:
            # PATCH payloads may omit entity/event; use current instance values.
            event_type = event_type or instance.event_type
            entity_type = entity_type or instance.entity_type

        # If event type/entity type is missing, no need to validate duplicates
        if not event_type or not entity_type:
            return data

        if instance:
            conditions_provided = 'conditions' in self.initial_data
            instance_has_conditions = instance.conditions.exists()

            if conditions_provided:
                update_conditions = self.initial_data.get('conditions', [])
                if update_conditions in (None, ''):
                    update_conditions = []
                update_has_conditions = isinstance(update_conditions, list) and len(update_conditions) > 0

                # Updating a conditional template to unconditional is only allowed
                # if no other unconditional template exists for the same combination.
                if instance_has_conditions and not update_has_conditions:
                    unconditional_exists_on_update = WorkflowTemplate.objects.filter(
                        event_type=event_type,
                        entity_type=entity_type
                    ).exclude(id=instance.id).annotate(
                        condition_count=models.Count('conditions')
                    ).filter(condition_count=0).exists()

                    if unconditional_exists_on_update:
                        raise serializers.ValidationError({
                            "conditions": "At least one condition is required because an unconditional workflow template already exists for this combination."
                        })

            # If we're updating and not changing the event/entity type, no need to validate duplicates
            if (instance.event_type == event_type and
                instance.entity_type == entity_type):
                return data
        
        # Check for existing workflows with same event_type and entity_type.
        existing_workflows = WorkflowTemplate.objects.filter(
            event_type=event_type,
            entity_type=entity_type
        )

        # Exclude current instance if updating
        if instance:
            existing_workflows = existing_workflows.exclude(id=instance.id)

        # Check if any existing workflow has no conditions (unconditional workflow).
        # Using condition count avoids fragile reverse-join null checks.
        unconditional_exists = existing_workflows.annotate(
            condition_count=models.Count('conditions')
        ).filter(condition_count=0).exists()

        # Get conditions from request data and normalise empty payload variants.
        # Clients sometimes send null/"" for empty arrays.
        conditions = self.initial_data.get('conditions', [])
        if conditions in (None, ''):
            conditions = []
        has_conditions = isinstance(conditions, list) and len(conditions) > 0

        if has_conditions:
            seen_fields = set()
            duplicate_fields = set()
            for condition in conditions:
                field_name = condition.get('field_name') if isinstance(condition, dict) else None
                if not field_name:
                    continue
                if field_name in seen_fields:
                    duplicate_fields.add(field_name)
                seen_fields.add(field_name)

            if duplicate_fields:
                duplicate_list = ", ".join(sorted(duplicate_fields))
                raise serializers.ValidationError({
                    "conditions": f"Each field can only be used once per workflow template. Duplicate field(s): {duplicate_list}."
                })

        # Validation rules:
        # 1. Only one unconditional workflow per event/entity/company combination
        # 4. Check for conflicting conditional workflows with same conditions

        if not has_conditions:  # Creating unconditional workflow
            if unconditional_exists:
                raise serializers.ValidationError({
                    "entity_type": "An unconditional workflow template already exists for this combination. Only one unconditional workflow per combination is allowed."
                })
        else:  # Creating conditional workflow
            # Check for conflicting conditional workflows with same conditions
            for existing_workflow in existing_workflows.annotate(
                condition_count=models.Count('conditions')
            ).filter(condition_count__gt=0).distinct():
                existing_conditions = existing_workflow.conditions.all()
                if self._conditions_conflict(conditions, existing_conditions):
                    raise serializers.ValidationError({
                        "conditions": f"A workflow template with conflicting conditions already exists for this combination."
                    })
        
        return data

    def _conditions_conflict(self, new_conditions, existing_conditions):
        """
        Check if new conditions conflict with existing conditions.
        Conditions conflict if ALL conditions match exactly.
        """
        if len(new_conditions) != len(existing_conditions):
            return False

        existing_condition_set = set()
        for condition in existing_conditions:
            key = f"{condition.field_name}_{condition.operator}_{condition.field_value}"
            existing_condition_set.add(key)

        new_condition_set = set()
        for new_condition in new_conditions:
            key = f"{new_condition.get('field_name')}_{new_condition.get('operator')}_{new_condition.get('field_value')}"
            new_condition_set.add(key)

        return existing_condition_set == new_condition_set


class UserRoleSerializer(serializers.ModelSerializer):
    """
    Serializer for the UserRole model.
    """
    class Meta:
        model = Role
        fields = ['id', 'name', 'description']
        read_only_fields = ['id']


class WorkflowRoleAssignmentSerializer(serializers.ModelSerializer):
    """
    Serializer for the WorkflowRoleAssignment model.
    """
    role_name = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkflowRoleAssignment
        fields = '__all__'
        read_only_fields = ['workflow_template']
        
    def get_role_name(self, obj):
        if obj.role:
            # Since role is a CharField, just return the value directly
            role = Role.objects.filter(id=obj.role).first()
            return role.name
        return ""


class WorkflowConditionSerializer(serializers.ModelSerializer):
    """
    Serializer for the WorkflowCondition model.
    """
    operator_name = serializers.SerializerMethodField()
    field_label = serializers.SerializerMethodField()
    display_value = serializers.SerializerMethodField()
    condition_type = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkflowCondition
        fields = '__all__'

    @staticmethod
    def _normalize_condition_value(value):
        """Convert condition values to a stable comparable representation."""
        return json.dumps(value, sort_keys=True, default=str)

    def _condition_key(self, field_name, operator, field_value):
        return (
            field_name,
            operator,
            self._normalize_condition_value(field_value),
        )

    def _build_condition_set(self, conditions_qs):
        return {
            self._condition_key(c.field_name, c.operator, c.field_value)
            for c in conditions_qs
        }

    def validate(self, data):
        """
        Ensure the same field_name is not duplicated within a workflow template.
        """
        workflow_template = data.get('workflow_template') or getattr(self.instance, 'workflow_template', None)
        field_name = data.get('field_name') or getattr(self.instance, 'field_name', None)

        if workflow_template and field_name:
            duplicate_qs = WorkflowCondition.objects.filter(
                workflow_template=workflow_template,
                field_name=field_name,
            )
            if self.instance:
                duplicate_qs = duplicate_qs.exclude(id=self.instance.id)

            if duplicate_qs.exists():
                raise serializers.ValidationError({
                    "field_name": "This field is already used in this workflow template condition."
                })

            # Prevent duplicate condition combinations across templates in the
            # same entity/event scope when adding/updating a condition.
            template_conditions_qs = WorkflowCondition.objects.filter(
                workflow_template=workflow_template,
            )
            if self.instance:
                template_conditions_qs = template_conditions_qs.exclude(id=self.instance.id)

            candidate_condition_set = self._build_condition_set(template_conditions_qs)
            candidate_condition_set.add(
                self._condition_key(
                    field_name,
                    data.get('operator') or getattr(self.instance, 'operator', None),
                    data.get('field_value', getattr(self.instance, 'field_value', None)),
                )
            )

            if candidate_condition_set:
                peer_templates = WorkflowTemplate.objects.filter(
                    entity_type=workflow_template.entity_type,
                    event_type=workflow_template.event_type,
                ).exclude(id=workflow_template.id).annotate(
                    condition_count=models.Count('conditions')
                ).filter(condition_count=len(candidate_condition_set))

                for peer_template in peer_templates:
                    peer_condition_set = self._build_condition_set(peer_template.conditions.all())
                    if peer_condition_set == candidate_condition_set:
                        raise serializers.ValidationError({
                            "conditions": "A workflow template with the same condition combination already exists for this entity and event."
                        })

        return data
        
    def get_operator_name(self, obj):
        if obj.operator:
            # Get the display name for the operator choice
            return obj.get_operator_display()
        return ""

    def get_field_label(self, obj):
        """
        Get the label for the field name.
        """
        if obj.field_name:
            # Get the field label from field service
            from apps.workflows.services.field_service import FieldService
            try:
                return FieldService._get_field_label(obj.field_name)
            except (ValueError, KeyError):
                pass
        return obj.field_name

    def get_display_value(self, obj):
        """
        Get the display value for the condition value.

        For IN / NOT_IN conditions the field_value is a list of UUIDs.
        Custom field slugs (``custom_fields.<slug>``) require special handling
        because the uuid_resolver only recognises them when nested under a
        ``custom_fields`` dict key.
        """
        if obj.field_value is None or not obj.field_name:
            return obj.field_value

        field_name = obj.field_name
        field_value = obj.field_value

        # Route custom field slugs through the resolver's custom_fields path
        if field_name.startswith("custom_fields."):
            slug = field_name.split(".", 1)[1]
            resolved = uuid_resolver.resolve_payload({"custom_fields": {slug: field_value}})
            return resolved.get("custom_fields", {}).get(slug, field_value)

        # Regular FK / choices fields — resolver handles both str and list values
        display_value = uuid_resolver.resolve_payload({field_name: field_value})
        return display_value.get(field_name, field_value)

    def get_condition_type(self, obj):
        if obj.field_name:
            return FieldService.get_field_type(obj.workflow_template.entity_type, obj.field_name)
        return None


class ConditionOperatorSerializer(serializers.ModelSerializer):
    """
    Serializer for the ConditionOperator model.
    """
    class Meta:
        model = ConditionOperator
        fields = '__all__'


class ApprovalLevelSerializer(serializers.ModelSerializer):
    """
    Serializer for the ApprovalLevel model.
    """
    approval_mode_display = serializers.SerializerMethodField(read_only=True)
    role_details = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = ApprovalLevel
        fields = [
            'id',
            'workflow_template',
            'level',
            'description',
            'approval_mode',
            'approval_mode_display',
            'approval_type',
            'user_role',
            'role_details',
            'specific_user',
            'reporting_level',
            'reminder_sla_value',
            'reminder_sla_unit',
            'escalation_sla_value',
            'escalation_sla_unit',
            'modifiable_fields',
            'approval_required',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'workflow_template', 'created_at', 'updated_at']
        extra_kwargs = {'level': {'required': False}}
    
    def get_approval_mode_display(self, obj):
        """
        Get the display name for the approval mode.
        
        Args:
            obj: The ApprovalLevel instance.
            
        Returns:
            str: The display name for the approval mode.
        """
        return obj.get_approval_mode_display()
    
    def get_role_details(self, obj):
        """
        Get the details of the user role.
        
        Args:
            obj: The ApprovalLevel instance.
            
        Returns:
            dict: The role details or None.
        """
        if obj.user_role:
            try:
                from apps.users.models import Role
                role = Role.objects.get(id=obj.user_role)
                return {
                    'id': str(role.id),
                    'name': role.name,
                    'description': role.description
                }
            except (Role.DoesNotExist, Exception):
                pass
        return None

    def validate(self, data):
        """
        Validate the approval level data.
        
        Args:
            data: The data to validate.
            
        Returns:
            dict: The validated data.
            
        Raises:
            serializers.ValidationError: If validation fails.
        """
        approval_mode = data.get('approval_mode')
        user_role = data.get('user_role')
        specific_user = data.get('specific_user')
        reporting_level = data.get('reporting_level')

        # Validate approval mode specific fields
        if approval_mode == 'user_role' and not user_role:
            raise serializers.ValidationError({
                'user_role': "User role is required when approval mode is User Role."
            })
        
        if approval_mode == 'specific_user' and not specific_user:
            raise serializers.ValidationError({
                'specific_user': "Specific user is required when approval mode is Specific User."
            })

        if approval_mode == 'specific_user' and specific_user:
            # specific_user is already a resolved User instance here (from
            # the PrimaryKeyRelatedField), so check has_app_access directly
            # on it rather than re-querying by id.
            from apps.core.validators import validate_user_has_app_access
            try:
                validate_user_has_app_access(specific_user, label="approvers")
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({'specific_user': exc.detail})


        if approval_mode == 'reporting_hierarchy' and not reporting_level:
            raise serializers.ValidationError({
                'reporting_level': "Reporting level is required when approval mode is Reporting Hierarchy."
            })
        
        # Validate reporting level range
        if reporting_level is not None and (reporting_level < 1 or reporting_level > 8):
            raise serializers.ValidationError({
                'reporting_level': "Reporting level must be between 1 and 8."
            })
        
        # Validate reminder SLA fields
        reminder_sla_value = data.get('reminder_sla_value')
        reminder_sla_unit = data.get('reminder_sla_unit')
        
        if reminder_sla_value is not None:
            if reminder_sla_value < 1:
                raise serializers.ValidationError({
                    'reminder_sla_value': "Reminder SLA value must be at least 1."
                })
            
            # Set reasonable maximum values based on the unit
            if reminder_sla_unit == 'minutes' and reminder_sla_value > 1440:  # 24 hours
                raise serializers.ValidationError({
                    'reminder_sla_value': "Reminder SLA value in minutes cannot exceed 1440 (24 hours)."
                })
            elif reminder_sla_unit == 'hours' and reminder_sla_value > 168:  # 7 days
                raise serializers.ValidationError({
                    'reminder_sla_value': "Reminder SLA value in hours cannot exceed 168 (7 days)."
                })
            elif reminder_sla_unit == 'days' and reminder_sla_value > 90:  # 3 months
                raise serializers.ValidationError({
                    'reminder_sla_value': "Reminder SLA value in days cannot exceed 90 (3 months)."
                })
        
        # Validate escalation SLA fields
        escalation_sla_value = data.get('escalation_sla_value')
        escalation_sla_unit = data.get('escalation_sla_unit')
        
        if escalation_sla_value is not None:
            if escalation_sla_value < 1:
                raise serializers.ValidationError({
                    'escalation_sla_value': "Escalation SLA value must be at least 1."
                })
            
            # Set reasonable maximum values based on the unit
            if escalation_sla_unit == 'minutes' and escalation_sla_value > 1440:  # 24 hours
                raise serializers.ValidationError({
                    'escalation_sla_value': "Escalation SLA value in minutes cannot exceed 1440 (24 hours)."
                })
            elif escalation_sla_unit == 'hours' and escalation_sla_value > 168:  # 7 days
                raise serializers.ValidationError({
                    'escalation_sla_value': "Escalation SLA value in hours cannot exceed 168 (7 days)."
                })
            elif escalation_sla_unit == 'days' and escalation_sla_value > 90:  # 3 months
                raise serializers.ValidationError({
                    'escalation_sla_value': "Escalation SLA value in days cannot exceed 90 (3 months)."
                })
        
        return data

    def create(self, validated_data):
        """
        Create approval level with auto-assigned level number.
        """
        workflow_template_id = self.context.get('view').kwargs.get('workflow_template_id') if self.context.get('view') else None

        if 'level' not in validated_data or validated_data.get('level') is None:
            if workflow_template_id:
                try:
                    with transaction.atomic():
                        max_level = ApprovalLevel.objects.filter(
                            workflow_template_id=workflow_template_id
                        ).select_for_update().aggregate(models.Max('level'))['level__max']
                        validated_data['level'] = (max_level or 0) + 1
                        return super().create(validated_data)
                except IntegrityError:
                    raise serializers.ValidationError({"level": "Failed to assign level. Please retry."})

        return super().create(validated_data)

