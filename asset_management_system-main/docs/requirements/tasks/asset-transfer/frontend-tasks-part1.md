# Asset Transfer Workflow Integration - Frontend Tasks (Part 1)

## Overview
This document outlines the first part of frontend tasks required to integrate asset transfer with the workflow trigger process. The goal is to update the frontend components to handle workflow-triggered asset transfers, display workflow status, and provide appropriate user feedback.

## Current Implementation Status
- Basic asset transfer forms exist (`TransferForm.tsx` and `BulkTransferForm.tsx`)
- Asset transfer service (`assetTransferService.ts`) handles API calls
- Asset transfer detail view exists (`TransferDetail.tsx`)
- No workflow status indicators or handling in the frontend

## Implementation Gaps
- No workflow status indicators for asset transfers
- No handling of workflow-triggered transfers in the frontend
- No way to view workflow details for an asset transfer
- No feedback to users when a workflow is triggered instead of direct creation

## Frontend Tasks

### 1. Update Asset Transfer Service
- **Task**: Update the asset transfer service to handle workflow-triggered transfers
- **Description**: Modify the `assetTransferService.ts` file to handle workflow-triggered transfers and add methods for retrieving workflow status.
- **Implementation Details**:
  - Add workflow-related fields to AssetTransferRequest interface
  - Add WorkflowDetails interface
  - Add method to get workflow details
  - Update createTransferRequest to handle workflow-triggered responses
  - Update createBulkTransferRequest to handle workflow-triggered responses
- **Acceptance Criteria**:
  - The service should be able to handle 202 Accepted responses with workflow transaction data
  - The service should provide methods to retrieve workflow details
  - The service should properly type workflow-related data

### 2. Update Asset Transfer Redux Slice
- **Task**: Update the asset transfer Redux slice to handle workflow-triggered transfers
- **Description**: Modify the asset transfer Redux slice to store and manage workflow-related data.
- **Implementation Details**:
  - Update state interface to include workflow-related fields
  - Update action creators to handle workflow-triggered responses
  - Add new action creators for workflow-related operations
  - Update reducers to handle workflow-related actions
- **Acceptance Criteria**:
  - The Redux slice should store workflow-related data
  - The Redux slice should provide actions for workflow-related operations
  - The Redux slice should handle workflow-triggered responses correctly

### 3. Create Workflow Status Component
- **Task**: Create a reusable component for displaying workflow status
- **Description**: Create a new component that displays the current status of a workflow, including approval levels and approvers.
- **Implementation Details**:
  - Create a new component file `WorkflowStatus.tsx`
  - Implement a component that displays workflow status, levels, and approvers
  - Style the component to clearly indicate the current status
  - Add support for different status types (pending, approved, rejected)
- **Acceptance Criteria**:
  - The component should display the current workflow status
  - The component should show all approval levels and their status
  - The component should indicate the current level
  - The component should be styled appropriately for different status types