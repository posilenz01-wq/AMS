# Asset Transfer Workflow Integration Tasks

## Overview
This document provides an index of tasks required to integrate asset transfer with the workflow trigger process. The goal is to modify the current implementation so that when an asset transfer is created, it checks for workflow templates, and if found, creates a workflow transaction instead of directly creating the asset transfer. Once all approval levels are completed, the actual asset transfer will be created.

## Current Implementation Status
- Basic workflow infrastructure is in place (templates, transactions, approval levels)
- `WorkflowTriggerMiddleware` exists for intercepting entity creation/update/deletion
- `AssetTransferWorkflowTrigger` class exists for triggering workflows for asset transfers
- Currently, the workflow is triggered manually in the `submit` action of the `AssetTransferRequestViewSet`
- Basic asset transfer forms exist (`TransferForm.tsx` and `BulkTransferForm.tsx`)
- Asset transfer service (`assetTransferService.ts`) handles API calls
- Asset transfer detail view exists (`TransferDetail.tsx`)

## Implementation Gaps
- Asset transfer creation is not integrated with the workflow trigger middleware
- Asset transfers are created directly, then workflows are triggered afterward
- No mechanism to create asset transfers only after workflow completion
- No URL patterns for asset transfers in the workflow trigger middleware
- No workflow status indicators for asset transfers in the frontend
- No handling of workflow-triggered transfers in the frontend
- No way to view workflow details for an asset transfer
- No feedback to users when a workflow is triggered instead of direct creation

## Task Index

### Workflow Integration Tasks

#### Backend Tasks
See [Backend Tasks](backend-tasks.md) for detailed backend implementation tasks.

1. Update Workflow Trigger Middleware
2. Create Asset Transfer Entity Status Service
3. Update Entity Status Service in Workflow Module
4. Update Workflow Transaction Completion Handler
5. Update Asset Transfer Views
6. Update Bulk Asset Transfer View
7. Update Asset Transfer Workflow Trigger
8. Create Workflow Trigger Service Method
9. Update Workflow Transaction Model
10. Create Database Migrations
11. Update Asset Transfer Model
12. Create Asset Transfer Migrations

#### Frontend Tasks
See [Frontend Tasks Part 1](frontend-tasks-part1.md) and [Frontend Tasks Part 2](frontend-tasks-part2.md) for detailed frontend implementation tasks.

1. Update Asset Transfer Service
2. Update Asset Transfer Redux Slice
3. Create Workflow Status Component
4. Update Transfer Form Component
5. Update Bulk Transfer Form Component
6. Update Transfer Detail Component
7. Create Workflow Detail View
8. Update Transfer List Component
9. Add Workflow Notification Component

### Reporting Tasks
See [Asset Transfer Reports](asset-transfer-reports.md) for detailed reporting implementation tasks.

#### Backend Tasks
1. Create Report Models
2. Implement Report Data Services
3. Implement API Endpoints
4. Implement Report Generation Logic
5. Update Permissions

#### Frontend Tasks
1. Create Report Card Component
2. Create Report Page Layout
3. Create Export Controls Component
4. Create Report Filter Components
5. Create Data Visualization Components
6. Implement Report API Integration

## Implementation Flow

1. First, implement the backend changes to integrate asset transfer with the workflow trigger middleware.
2. Update the models and create the necessary migrations.
3. Implement the entity status services to handle asset transfer creation after workflow completion.
4. Update the frontend service to handle workflow-triggered responses.
5. Update the frontend components to display workflow status and provide appropriate user feedback.
6. Create new components for displaying workflow details and notifications.
7. Test the entire flow from asset transfer creation to workflow completion and asset transfer creation.

## Dependencies
- Requires workflow template system
- Depends on condition builder
- Requires approval level configuration
- Depends on notification system
- Requires Celery integration for asynchronous processing
