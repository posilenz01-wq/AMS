"""
Tests for asset transfer workflow integration.
"""

import uuid
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
from unittest.mock import patch, MagicMock

from apps.assets.models import Asset
from apps.master.models import Location
from apps.company.models import Department, Company
from apps.assets.transfers.models import (
    AssetTransferRequest,
    AssetTransferHistory,
    TransferReason,
    TransferStatus
)
from apps.assets.transfers.workflow_triggers import AssetTransferWorkflowTrigger
from apps.assets.transfers.workflow_handlers import AssetTransferApprovalHandler
from apps.workflows.models_transaction import WorkflowTransaction, WorkflowStatus

User = get_user_model()


class AssetTransferWorkflowIntegrationTestCase(TestCase):
    """
    Test case for asset transfer workflow integration.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            code="TC",
            address="Test Address",
            city="Test City",
            state="Test State",
            country="Test Country",
            zip_code="12345"
        )
        
        # Create locations
        self.from_location = Location.objects.create(
            name="From Location",
            code="FL",
            address="From Address",
            city="From City",
            state="From State",
            country="From Country",
            zip_code="12345",
            company=self.company
        )
        
        self.to_location = Location.objects.create(
            name="To Location",
            code="TL",
            address="To Address",
            city="To City",
            state="To State",
            country="To Country",
            zip_code="67890",
            company=self.company
        )
        
        # Create departments
        self.current_department = Department.objects.create(
            name="Current Department",
            code="CD",
            company=self.company
        )
        
        self.target_department = Department.objects.create(
            name="Target Department",
            code="TD",
            company=self.company
        )
        
        # Create users
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="password",
            is_staff=True,
            is_superuser=True
        )
        
        self.regular_user = User.objects.create_user(
            username="regular",
            email="regular@example.com",
            password="password"
        )
        
        # Add company to users
        self.admin_user.companies.add(self.company)
        self.regular_user.companies.add(self.company)
        
        # Create assets
        self.asset1 = Asset.objects.create(
            asset_name="Test Asset 1",
            asset_code="TA001",
            location=self.from_location,
            custodian=self.regular_user,
            department=self.current_department,
            company=self.company
        )
        
        self.asset2 = Asset.objects.create(
            asset_name="Test Asset 2",
            asset_code="TA002",
            location=self.from_location,
            custodian=self.regular_user,
            department=self.current_department,
            company=self.company
        )
        
        # Create a transfer request
        self.transfer_request = AssetTransferRequest.objects.create(
            reason=TransferReason.RELOCATION,
            from_location=self.from_location,
            to_location=self.to_location,
            current_custodian=self.regular_user,
            target_custodian=self.admin_user,
            current_department=self.current_department,
            target_department=self.target_department,
            transfer_cost=Decimal("100.00"),
            status=TransferStatus.DRAFT,
            comments="Test transfer request",
            created_by=self.regular_user
        )
        self.transfer_request.assets.add(self.asset1)
        
        # Set up API client
        self.client = APIClient()
    
    @patch('apps.workflows.services.workflow_trigger_service.WorkflowTriggerService.trigger_workflow')
    def test_workflow_triggering(self, mock_trigger_workflow):
        """
        Test workflow triggering for asset transfers.
        """
        # Mock the workflow trigger service response
        mock_workflow_transaction = MagicMock()
        mock_workflow_transaction.id = uuid.uuid4()
        mock_workflow_transaction.transaction_id = "WF2025000001"
        
        mock_trigger_workflow.return_value = {
            'success': True,
            'transaction': {
                'id': mock_workflow_transaction.id,
                'transaction_id': mock_workflow_transaction.transaction_id,
                'workflow_template': {
                    'id': uuid.uuid4(),
                    'name': 'Asset Transfer Workflow'
                },
                'status': WorkflowStatus.PENDING,
                'current_approval_level': 1,
                'submission_date': timezone.now(),
                'estimated_completion_date': None,
                'entity_creation_status': 'pending'
            }
        }
        
        # Trigger the workflow
        result = AssetTransferWorkflowTrigger.trigger_workflow(self.transfer_request, self.regular_user)
        
        # Verify the workflow was triggered
        self.assertTrue(result['success'])
        self.assertEqual(result['transaction']['transaction_id'], mock_workflow_transaction.transaction_id)
        
        # Verify the trigger_workflow method was called with the correct arguments
        mock_trigger_workflow.assert_called_once()
        args, kwargs = mock_trigger_workflow.call_args
        
        # Check entity_type
        self.assertEqual(kwargs['entity_type'], 'asset_transfer')
        
        # Check event_type
        self.assertEqual(kwargs['event_type'], 'create')
        
        # Check user
        self.assertEqual(kwargs['user'], self.regular_user)
        
        # Check reference_object_id
        self.assertEqual(kwargs['reference_object_id'], str(self.transfer_request.id))
        
        # Check form_data
        form_data = kwargs['form_data']
        self.assertEqual(form_data['transfer_request_id'], str(self.transfer_request.id))
        self.assertEqual(form_data['reason'], self.transfer_request.reason)
        self.assertEqual(form_data['from_location'], str(self.transfer_request.from_location.id))
        self.assertEqual(form_data['to_location'], str(self.transfer_request.to_location.id))
        self.assertEqual(form_data['asset_count'], 1)
    
    @patch('apps.assets.transfers.services.asset_transfer_service.AssetTransferService.process_transfer_request')
    def test_workflow_approval_handler(self, mock_process_transfer_request):
        """
        Test workflow approval handler for asset transfers.
        """
        # Mock the process_transfer_request method
        mock_process_transfer_request.return_value = True
        
        # Create a workflow transaction
        workflow_transaction = WorkflowTransaction.objects.create(
            transaction_id="WF2025000001",
            workflow_template=None,  # Mock, not needed for this test
            initiator=self.regular_user,
            status=WorkflowStatus.APPROVED,
            current_approval_level=1,
            form_data={},
            reference_object_type='asset_transfer',
            reference_object_id=str(self.transfer_request.id)
        )
        
        # Call the approval handler
        result = AssetTransferApprovalHandler.handle_approval(workflow_transaction)
        
        # Verify the approval was handled successfully
        self.assertTrue(result)
        
        # Verify the transfer request was updated
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.APPROVED)
        self.assertEqual(self.transfer_request.workflow_instance, workflow_transaction)
        
        # Verify the process_transfer_request method was called
        mock_process_transfer_request.assert_called_once_with(self.transfer_request, self.regular_user)
    
    @patch('apps.assets.transfers.services.asset_transfer_service.AssetTransferService.process_bulk_transfer')
    def test_workflow_approval_handler_bulk_transfer(self, mock_process_bulk_transfer):
        """
        Test workflow approval handler for bulk asset transfers.
        """
        # Create a bulk transfer request
        bulk_transfer_request = AssetTransferRequest.objects.create(
            reason=TransferReason.RELOCATION,
            from_location=self.from_location,
            to_location=self.to_location,
            current_custodian=self.regular_user,
            target_custodian=self.admin_user,
            current_department=self.current_department,
            target_department=self.target_department,
            transfer_cost=Decimal("200.00"),
            status=TransferStatus.PENDING,
            comments="Bulk transfer request",
            created_by=self.regular_user
        )
        bulk_transfer_request.assets.add(self.asset1, self.asset2)
        
        # Mock the process_bulk_transfer method
        mock_process_bulk_transfer.return_value = (True, [])
        
        # Create a workflow transaction
        workflow_transaction = WorkflowTransaction.objects.create(
            transaction_id="WF2025000002",
            workflow_template=None,  # Mock, not needed for this test
            initiator=self.regular_user,
            status=WorkflowStatus.APPROVED,
            current_approval_level=1,
            form_data={},
            reference_object_type='bulk_asset_transfer',
            reference_object_id=str(bulk_transfer_request.id)
        )
        
        # Override the _determine_entity_type method to return 'bulk_asset_transfer'
        with patch('apps.assets.transfers.workflow_triggers.AssetTransferWorkflowTrigger._determine_entity_type', return_value='bulk_asset_transfer'):
            # Call the approval handler
            result = AssetTransferApprovalHandler.handle_approval(workflow_transaction)
            
            # Verify the approval was handled successfully
            self.assertTrue(result)
            
            # Verify the transfer request was updated
            bulk_transfer_request.refresh_from_db()
            self.assertEqual(bulk_transfer_request.status, TransferStatus.APPROVED)
            self.assertEqual(bulk_transfer_request.workflow_instance, workflow_transaction)
            
            # Verify the process_bulk_transfer method was called
            mock_process_bulk_transfer.assert_called_once_with(bulk_transfer_request, self.regular_user)
    
    def test_workflow_rejection_handler(self):
        """
        Test workflow rejection handler for asset transfers.
        """
        # Create a workflow transaction
        workflow_transaction = WorkflowTransaction.objects.create(
            transaction_id="WF2025000003",
            workflow_template=None,  # Mock, not needed for this test
            initiator=self.regular_user,
            status=WorkflowStatus.REJECTED,
            current_approval_level=1,
            form_data={},
            reference_object_type='asset_transfer',
            reference_object_id=str(self.transfer_request.id)
        )
        
        # Call the rejection handler
        result = AssetTransferApprovalHandler.handle_rejection(workflow_transaction)
        
        # Verify the rejection was handled successfully
        self.assertTrue(result)
        
        # Verify the transfer request was updated
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.REJECTED)
        self.assertEqual(self.transfer_request.workflow_instance, workflow_transaction)
    
    def test_error_handling(self):
        """
        Test error handling in workflow integration.
        """
        # Test with invalid reference object ID
        workflow_transaction = WorkflowTransaction.objects.create(
            transaction_id="WF2025000004",
            workflow_template=None,  # Mock, not needed for this test
            initiator=self.regular_user,
            status=WorkflowStatus.APPROVED,
            current_approval_level=1,
            form_data={},
            reference_object_type='asset_transfer',
            reference_object_id=str(uuid.uuid4())  # Non-existent ID
        )
        
        # Call the approval handler
        result = AssetTransferApprovalHandler.handle_approval(workflow_transaction)
        
        # Verify the approval failed
        self.assertFalse(result)
        
        # Test with missing reference object ID
        workflow_transaction.reference_object_id = ""
        workflow_transaction.save()
        
        # Call the approval handler
        result = AssetTransferApprovalHandler.handle_approval(workflow_transaction)
        
        # Verify the approval failed
        self.assertFalse(result)
