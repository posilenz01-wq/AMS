"""
Service for handling workflow template priorities.
"""

from django.db.models import F
from apps.workflows.models import WorkflowTemplate


class WorkflowPriorityService:
    """
    Service for handling workflow template priorities.
    """
    
    @staticmethod
    def get_workflows_in_priority_order(entity_type=None, event_type=None):
        """
        Get workflow templates in priority order (lower priority values first).
        
        Args:
            entity_type: Optional entity type filter.
            event_type: Optional event type filter.
            
        Returns:
            QuerySet: Workflow templates ordered by priority.
        """
        queryset = WorkflowTemplate.objects.filter()
        
        if entity_type:
            queryset = queryset.filter(entity_type=entity_type)
        
        if event_type:
            queryset = queryset.filter(event_type=event_type)
        
        return queryset.order_by('priority', 'name')
    
    @staticmethod
    def resolve_conflicts(workflows):
        """
        Resolve conflicts when multiple workflows apply.
        
        This method takes a list of workflow templates and returns the one
        with the highest priority (lowest priority value).
        
        Args:
            workflows: List of workflow templates.
            
        Returns:
            WorkflowTemplate: The highest priority workflow template.
        """
        if not workflows:
            return None
        
        # Sort workflows by priority (ascending)
        sorted_workflows = sorted(workflows, key=lambda w: w.priority)
        
        # Return the highest priority workflow (lowest priority value)
        return sorted_workflows[0]
    
    @staticmethod
    def reorder_priorities(start_priority=10, step=10):
        """
        Reorder priorities for all workflow templates.
        
        This method assigns new priority values to all workflow templates,
        starting from the specified start_priority and incrementing by step.
        
        Args:
            start_priority: The starting priority value.
            step: The increment step.
            
        Returns:
            int: The number of updated workflow templates.
        """
        workflows = WorkflowTemplate.objects.all().order_by('priority', 'name')
        
        current_priority = start_priority
        updated_count = 0
        
        for workflow in workflows:
            if workflow.priority != current_priority:
                workflow.priority = current_priority
                workflow.save(update_fields=["priority", "updated_at"])
                updated_count += 1
            
            current_priority += step
        
        return updated_count
    
    @staticmethod
    def shift_priorities(workflow_id, new_priority):
        """
        Shift priorities to accommodate a new priority value.
        
        This method shifts the priorities of other workflow templates to
        accommodate a new priority value for the specified workflow template.
        
        Args:
            workflow_id: The ID of the workflow template to update.
            new_priority: The new priority value.
            
        Returns:
            tuple: (updated_workflow, affected_count)
        """
        try:
            workflow = WorkflowTemplate.objects.get(pk=workflow_id)
            old_priority = workflow.priority
            
            # If the priority hasn't changed, no need to shift
            if old_priority == new_priority:
                return workflow, 0
            
            # Update the workflow's priority
            workflow.priority = new_priority
            workflow.save(update_fields=["priority", "updated_at"])
            
            # Shift other workflows' priorities
            if new_priority < old_priority:
                # Moving up in priority (lower value), shift down workflows in between
                affected = WorkflowTemplate.objects.filter(
                    priority__gte=new_priority,
                    priority__lt=old_priority
                ).exclude(pk=workflow_id)
                
                affected_count = affected.update(priority=F('priority') + 1)
            else:
                # Moving down in priority (higher value), shift up workflows in between
                affected = WorkflowTemplate.objects.filter(
                    priority__gt=old_priority,
                    priority__lte=new_priority
                ).exclude(pk=workflow_id)
                
                affected_count = affected.update(priority=F('priority') - 1)
            
            return workflow, affected_count
        
        except WorkflowTemplate.DoesNotExist:
            return None, 0