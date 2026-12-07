"""
API views for workflow template import and export.
"""

import json
import yaml
import xml.etree.ElementTree as ET
from xml.dom import minidom
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.core.permissions.role_permissions import IsAuthenticated

from django.utils.translation import gettext_lazy as _
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.workflows.models import (
    WorkflowTemplate, WorkflowCondition, ApprovalLevel
)


class TemplateImportExportViewSet(viewsets.ViewSet):
    """
    ViewSet for workflow template import and export.
    """
    permission_classes = [IsAuthenticated]
    
    
    @action(detail=True, methods=['get'], url_path='export')
    def export_template(self, request, pk=None):
        """
        Export a workflow template to a standard format.
        """
        try:
            template = WorkflowTemplate.objects.get(pk=pk)
        except WorkflowTemplate.DoesNotExist:
            return Response(
                {'error': _('Workflow template not found.')},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get format from query parameters (default to JSON)
        export_format = request.query_params.get('format', 'json').lower()
        
        # Get conditions and approval levels
        conditions = WorkflowCondition.objects.filter(workflow_template=template)
        approval_levels = ApprovalLevel.objects.filter(workflow_template=template).order_by('level')
        
        # Create template data
        template_data = {
            'id': str(template.id),
            'name': template.name,
            'description': template.description,
            'entity_type': template.entity_type,
            'event_type': template.event_type,
            'priority': template.priority,
            'is_system_template': template.is_system_template,
            'version': template.version,
            'created_at': template.created_at.isoformat(),
            'updated_at': template.updated_at.isoformat(),
            'created_by': template.created_by.username if template.created_by else None,
            'conditions': [
                {
                    'field_name': condition.field_name,
                    'operator': condition.operator,
                    'value': condition.value
                }
                for condition in conditions
            ],
            'approval_levels': [
                {
                    'level': level.level,
                    'description': level.description,
                    'approval_mode': level.approval_mode,
                    'approval_type': level.approval_type,
                    'user_role': level.user_role,
                    'specific_user': str(level.specific_user.id) if level.specific_user else None,
                    'reporting_level': level.reporting_level,
                    'reminder_sla_value': level.reminder_sla_value,
                    'reminder_sla_unit': level.reminder_sla_unit,
                    'parallel_approvers_required': level.parallel_approvers_required,
                    'conditional_field': level.conditional_field,
                    'conditional_operator': level.conditional_operator,
                    'conditional_value': level.conditional_value
                }
                for level in approval_levels
            ]
        }
        
        # Export in the requested format
        if export_format == 'json':
            return Response(template_data)
        elif export_format == 'xml':
            # Convert to XML
            root = ET.Element('workflow_template')
            
            # Add template attributes
            for key, value in template_data.items():
                if key not in ['conditions', 'approval_levels']:
                    if value is not None:
                        ET.SubElement(root, key).text = str(value)
            
            # Add conditions
            conditions_elem = ET.SubElement(root, 'conditions')
            for condition in template_data['conditions']:
                condition_elem = ET.SubElement(conditions_elem, 'condition')
                for key, value in condition.items():
                    if value is not None:
                        ET.SubElement(condition_elem, key).text = str(value)
            
            # Add approval levels
            levels_elem = ET.SubElement(root, 'approval_levels')
            for level in template_data['approval_levels']:
                level_elem = ET.SubElement(levels_elem, 'approval_level')
                for key, value in level.items():
                    if value is not None:
                        ET.SubElement(level_elem, key).text = str(value)
            
            # Convert to string
            xml_string = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")
            
            return Response({'xml': xml_string})
        elif export_format == 'yaml':
            # Convert to YAML
            yaml_string = yaml.dump(template_data, default_flow_style=False)
            
            return Response({'yaml': yaml_string})
        else:
            return Response(
                {'error': _('Unsupported export format.')},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'], url_path='batch-export')
    def batch_export(self, request):
        """
        Export multiple workflow templates.
        """
        # Get template IDs from request data
        template_ids = request.data.get('template_ids', [])
        if not template_ids:
            return Response(
                {'error': _('No template IDs provided.')},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get format from query parameters (default to JSON)
        export_format = request.query_params.get('format', 'json').lower()
        
        # Get templates
        templates = WorkflowTemplate.objects.filter(id__in=template_ids)
        if not templates:
            return Response(
                {'error': _('No templates found.')},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Export templates
        exported_templates = []
        for template in templates:
            # Get conditions and approval levels
            conditions = WorkflowCondition.objects.filter(workflow_template=template)
            approval_levels = ApprovalLevel.objects.filter(workflow_template=template).order_by('level')
            
            # Create template data
            template_data = {
                'id': str(template.id),
                'name': template.name,
                'description': template.description,
                'entity_type': template.entity_type,
                'event_type': template.event_type,
                'priority': template.priority,
                'is_system_template': template.is_system_template,
                'version': template.version,
                'created_at': template.created_at.isoformat(),
                'updated_at': template.updated_at.isoformat(),
                'created_by': template.created_by.username if template.created_by else None,
                'conditions': [
                    {
                        'field_name': condition.field_name,
                        'operator': condition.operator,
                        'value': condition.value
                    }
                    for condition in conditions
                ],
                'approval_levels': [
                    {
                        'level': level.level,
                        'description': level.description,
                        'approval_mode': level.approval_mode,
                        'approval_type': level.approval_type,
                        'user_role': level.user_role,
                        'specific_user': str(level.specific_user.id) if level.specific_user else None,
                        'reporting_level': level.reporting_level,
                        'reminder_sla_value': level.reminder_sla_value,
                        'reminder_sla_unit': level.reminder_sla_unit,
                        'parallel_approvers_required': level.parallel_approvers_required,
                        'conditional_field': level.conditional_field,
                        'conditional_operator': level.conditional_operator,
                        'conditional_value': level.conditional_value
                    }
                    for level in approval_levels
                ]
            }
            
            exported_templates.append(template_data)
        
        # Export in the requested format
        if export_format == 'json':
            return Response({'templates': exported_templates})
        elif export_format == 'xml':
            # Convert to XML
            root = ET.Element('workflow_templates')
            
            for template_data in exported_templates:
                template_elem = ET.SubElement(root, 'workflow_template')
                
                # Add template attributes
                for key, value in template_data.items():
                    if key not in ['conditions', 'approval_levels']:
                        if value is not None:
                            ET.SubElement(template_elem, key).text = str(value)
                
                # Add conditions
                conditions_elem = ET.SubElement(template_elem, 'conditions')
                for condition in template_data['conditions']:
                    condition_elem = ET.SubElement(conditions_elem, 'condition')
                    for key, value in condition.items():
                        if value is not None:
                            ET.SubElement(condition_elem, key).text = str(value)
                
                # Add approval levels
                levels_elem = ET.SubElement(template_elem, 'approval_levels')
                for level in template_data['approval_levels']:
                    level_elem = ET.SubElement(levels_elem, 'approval_level')
                    for key, value in level.items():
                        if value is not None:
                            ET.SubElement(level_elem, key).text = str(value)
            
            # Convert to string
            xml_string = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")
            
            return Response({'xml': xml_string})
        elif export_format == 'yaml':
            # Convert to YAML
            yaml_string = yaml.dump({'templates': exported_templates}, default_flow_style=False)
            
            return Response({'yaml': yaml_string})
        else:
            return Response(
                {'error': _('Unsupported export format.')},
                status=status.HTTP_400_BAD_REQUEST
            )
    
