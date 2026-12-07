# Asset Dashboard Metrics Tasks

This document outlines the implementation tasks for the Asset Dashboard Metrics features that provide key performance indicators and summary statistics for the asset management system.

## Backend Tasks

### API Endpoints

#### Combined Dashboard Metrics API

- **GET /api/v1/reporting/dashboard/metrics/summary**
  - **Purpose**: Retrieve all summary metrics in a single call
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "metricType": "dashboardSummary",
      "lastUpdated": "2025-09-05T14:30:00Z",
      "assetSummary": {
        "totalAssets": 1487,
        "assetsCreatedThisMonth": 42
      },
      "transferSummary": {
        "totalTransfersThisMonth": 28,
        "pendingTransfers": 15
      },
      "disposalSummary": {
        "totalDisposalsThisMonth": 18,
        "pendingDisposals": 8
      },
      "workflowSummary": {
        "approvedThisMonth": 32,
        "pendingApprovals": 14
      },
      "auditSummary": {
        "totalAuditsThisMonth": 12,
        "pendingAudits": 5
      },
      "activitySummary": {
        "pendingActivities": 23
      }
    }
    ```

### Business Logic

The implementation uses Django's ORM for efficient data retrieval and aggregation:

#### Combined Dashboard Metrics

```python
def get_dashboard_summary_metrics(self, filters=None):
    """
    Get all dashboard summary metrics in a single call.
    """
    from datetime import datetime, timedelta
    from dateutil.relativedelta import relativedelta
    from apps.assets.models import Asset
    from apps.assets.transfers.models import AssetTransferRequest
    from apps.assets.disposals.models import AssetDisposal
    from apps.audit.models import AuditRequest
    
    # Get current date and first day of current month
    today = datetime.now().date()
    first_day_current_month = today.replace(day=1)
    
    # Apply company filter if provided
    company_filter = {}
    if filters and 'company_id' in filters:
        company_filter['company_id'] = filters['company_id']
    
    # 1. Asset Summary Metrics
    # Start with base query
    asset_query = Asset.objects.filter(is_active=True, **company_filter)
    
    # Get total assets count
    total_assets = asset_query.count()
    
    # Get assets created this month
    assets_this_month = asset_query.filter(
        created_at__date__gte=first_day_current_month,
        created_at__date__lte=today
    ).count()
    
    # 2. Transfer Summary Metrics
    # Start with base query
    transfer_query = AssetTransferRequest.objects.filter(**company_filter)
    
    # Get transfers created this month
    transfers_this_month = transfer_query.filter(
        created_at__date__gte=first_day_current_month,
        created_at__date__lte=today
    ).count()
    
    # Get pending transfers
    pending_transfers = transfer_query.filter(
        status__name__in=['Pending', 'Approved', 'In Transit']
    ).count()
    
    # 3. Disposal Summary Metrics
    # Start with base query
    disposal_query = AssetDisposal.objects.filter(**company_filter)
    
    # Get disposals created this month
    disposals_this_month = disposal_query.filter(
        created_at__date__gte=first_day_current_month,
        created_at__date__lte=today
    ).count()
    
    # Get pending disposals
    pending_disposals = disposal_query.filter(
        status__name__in=['Pending', 'Approved', 'In Progress']
    ).count()
    
    # 4. Workflow Summary Metrics
    # Start with base query
    from apps.workflows.models import WorkflowInstance
    workflow_query = WorkflowInstance.objects.filter(**company_filter)
    
    # Get workflows approved this month
    workflows_approved_this_month = workflow_query.filter(
        status='approved',
        updated_at__date__gte=first_day_current_month,
        updated_at__date__lte=today
    ).count()
    
    # Get pending workflow approvals
    pending_workflow_approvals = workflow_query.filter(
        status='pending'
    ).count()
    
    # 5. Audit Summary Metrics
    # Start with base query
    audit_query = AuditRequest.objects.filter(**company_filter)
    
    # Get audits created this month
    audits_this_month = audit_query.filter(
        created_at__date__gte=first_day_current_month,
        created_at__date__lte=today
    ).count()
    
    # Get pending audits
    pending_audits = audit_query.filter(
        status__name__in=['Pending', 'In Progress']
    ).count()
    
    # 6. Activity Summary Metrics
    # Start with base query
    from apps.schedule.models import Activity
    activity_query = Activity.objects.filter(**company_filter)
    
    # Get pending activities
    pending_activities = activity_query.filter(
        status='pending'
    ).count()
    
    # Combine all metrics
    return {
        "metricType": "dashboardSummary",
        "lastUpdated": datetime.now().isoformat(),
        "assetSummary": {
            "totalAssets": total_assets,
            "assetsCreatedThisMonth": assets_this_month
        },
        "transferSummary": {
            "totalTransfersThisMonth": transfers_this_month,
            "pendingTransfers": pending_transfers
        },
        "disposalSummary": {
            "totalDisposalsThisMonth": disposals_this_month,
            "pendingDisposals": pending_disposals
        },
        "workflowSummary": {
            "approvedThisMonth": workflows_approved_this_month,
            "pendingApprovals": pending_workflow_approvals
        },
        "auditSummary": {
            "totalAuditsThisMonth": audits_this_month,
            "pendingAudits": pending_audits
        },
        "activitySummary": {
            "pendingActivities": pending_activities
        }
    }
```

## Frontend Tasks

### UI Components

#### Dashboard Metrics Card Component

- Create a reusable component to display summary metrics as cards
- Support different card styles (primary, success, warning, danger)
- Include title, value, and simple visual indicator
- Support loading state and error handling

#### Dashboard Metrics Container Component

- Create a container component to layout all metric cards in a grid
- Implement responsive layout for different screen sizes
- Add refresh button and last updated timestamp
- Include loading state and error handling for all cards

### API Calls

#### Dashboard Metrics Service

```typescript
// dashboard-metrics.service.ts
import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ApiEndpoints } from './ApiUrls';

export interface DashboardSummaryData {
  metricType: string;
  lastUpdated: string;
  assetSummary: {
    totalAssets: number;
    assetsCreatedThisMonth: number;
  };
  transferSummary: {
    totalTransfersThisMonth: number;
    pendingTransfers: number;
  };
  disposalSummary: {
    totalDisposalsThisMonth: number;
    pendingDisposals: number;
  };
  workflowSummary: {
    approvedThisMonth: number;
    pendingApprovals: number;
  };
  auditSummary: {
    totalAuditsThisMonth: number;
    pendingAudits: number;
  };
  activitySummary: {
    pendingActivities: number;
  };
}

export interface DashboardFilters {
  company_id?: string;
  department_id?: string;
}

@Injectable({
  providedIn: 'root'
})
export class DashboardMetricsService {
  constructor(private http: HttpClient) {}
  
  getDashboardSummary(filters?: DashboardFilters): Observable<DashboardSummaryData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<DashboardSummaryData>('/api/v1/reporting/dashboard/metrics/summary', { params });
  }
}
```

#### Dashboard Metrics Component

```typescript
// dashboard-metrics.component.ts
import { Component, OnInit, OnDestroy } from '@angular/core';
import { Subscription, interval } from 'rxjs';
import { DashboardMetricsService, DashboardSummaryData, DashboardFilters } from './dashboard-metrics.service';

@Component({
  selector: 'app-dashboard-metrics',
  templateUrl: './dashboard-metrics.component.html',
  styleUrls: ['./dashboard-metrics.component.scss']
})
export class DashboardMetricsComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  
  dashboardSummary: DashboardSummaryData;
  filters: DashboardFilters = {};
  isLoading = false;
  error = null;
  
  constructor(private metricsService: DashboardMetricsService) {}
  
  ngOnInit() {
    this.loadDashboardSummary();
    this.setupAutoRefresh();
  }
  
  loadDashboardSummary() {
    this.isLoading = true;
    this.error = null;
    
    this.metricsService.getDashboardSummary(this.filters).subscribe(
      data => {
        this.dashboardSummary = data;
        this.isLoading = false;
      },
      error => {
        console.error('Failed to load dashboard summary', error);
        this.error = 'Failed to load dashboard metrics. Please try again.';
        this.isLoading = false;
      }
    );
  }
  
  applyFilters(filters: DashboardFilters) {
    this.filters = filters;
    this.loadDashboardSummary();
  }
  
  clearFilters() {
    this.filters = {};
    this.loadDashboardSummary();
  }
  
  setupAutoRefresh() {
    // Set up refresh interval (e.g., every 5 minutes)
    this.refreshSubscription = interval(300000).subscribe(() => {
      this.loadDashboardSummary();
    });
  }
  
  ngOnDestroy() {
    if (this.refreshSubscription) {
      this.refreshSubscription.unsubscribe();
    }
  }
}
```

#### Dashboard Metrics Container Implementation

```typescript
// DashboardMetricsContainer.tsx
import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Button,
  useTheme
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Inventory as InventoryIcon,
  SwapHoriz as SwapHorizIcon,
  DeleteOutline as DeleteOutlineIcon,
  AssignmentTurnedIn as AssignmentTurnedInIcon,
  CheckCircleOutline as CheckCircleOutlineIcon,
  PendingActions as PendingActionsIcon,
  EventNote as EventNoteIcon
} from '@mui/icons-material';
import MetricsCard from './MetricsCard';
import dashboardMetricsService, { DashboardSummaryData, DashboardFilters } from '../../../services/dashboardMetricsService';

// Props interface
interface DashboardMetricsContainerProps {
  filters?: DashboardFilters;
}

const DashboardMetricsContainer: React.FC<DashboardMetricsContainerProps> = ({
  filters
}) => {
  const theme = useTheme();
  const [summaryData, setSummaryData] = useState<DashboardSummaryData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  
  // Load dashboard summary data
  const loadDashboardSummary = () => {
    setLoading(true);
    setError(null);
    
    dashboardMetricsService.getDashboardSummary(filters)
      .then(response => {
        console.log('Dashboard summary data:', response.data);
        setSummaryData(response.data);
        setLastUpdated(new Date().toLocaleTimeString());
        setLoading(false);
      })
      .catch(err => {
        console.error('Error loading dashboard summary:', err);
        setError('Failed to load dashboard metrics');
        setLoading(false);
      });
  };
  
  // Handle refresh
  const handleRefresh = () => {
    loadDashboardSummary();
  };
  
  // Load data on mount and when filters change
  useEffect(() => {
    loadDashboardSummary();
    
    // Set up auto-refresh (every 5 minutes)
    const interval = setInterval(() => {
      loadDashboardSummary();
    }, 300000);
    
    // Clean up interval on unmount
    return () => clearInterval(interval);
  }, [JSON.stringify(filters)]);
  
  // Render loading state
  if (loading && !summaryData) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <CircularProgress />
      </Box>
    );
  }
  
  // Render error state
  if (error && !summaryData) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <Typography color="error" sx={{ mb: 2 }}>{error}</Typography>
        <Button
          variant="contained"
          color="primary"
          onClick={handleRefresh}
          startIcon={<RefreshIcon />}
        >
          Retry
        </Button>
      </Box>
    );
  }
  
  return (
    <Box sx={{ width: '100%' }}>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3
        }}
      >
        <Typography
          variant="h6"
          sx={{
            fontWeight: 600,
            color: theme.palette.text.primary
          }}
        >
          Dashboard Metrics
        </Typography>
        
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
            disabled={loading}
          >
            Refresh
          </Button>
        </Box>
      </Box>
      
      {/* Last updated timestamp */}
      {lastUpdated && (
        <Typography
          variant="caption"
          sx={{
            display: 'block',
            mb: 2,
            color: theme.palette.text.secondary
          }}
        >
          Last updated: {lastUpdated}
        </Typography>
      )}
      
      {/* Metrics grid */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr 1fr' }, gap: 3 }}>
        {/* Asset Summary */}
        <Box>
          <MetricsCard
            title="Total Assets"
            value={summaryData?.data.assetSummary.totalAssets.toString() || '0'}
            subtitle="Assets in the system"
            icon={<InventoryIcon />}
            color="primary"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="New Assets"
            value={summaryData?.data.assetSummary.assetsCreatedThisMonth.toString() || '0'}
            subtitle="Created this month"
            icon={<InventoryIcon />}
            color="success"
            loading={loading}
          />
        </Box>
        
        {/* Transfer Summary */}
        <Box>
          <MetricsCard
            title="Asset Transferred"
            value={summaryData?.data.transferSummary.totalTransfersThisMonth.toString() || '0'}
            subtitle="this month"
            icon={<SwapHorizIcon />}
            color="info"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Pending Transfers"
            value={summaryData?.data.transferSummary.pendingTransfers.toString() || '0'}
            subtitle="Awaiting action"
            icon={<SwapHorizIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
        
        {/* Disposal Summary */}
        <Box>
          <MetricsCard
            title="Assets Disposed"
            value={summaryData?.data.disposalSummary.totalDisposalsThisMonth.toString() || '0'}
            subtitle="this month"
            icon={<DeleteOutlineIcon />}
            color="error"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Pending Disposals"
            value={summaryData?.data.disposalSummary.pendingDisposals.toString() || '0'}
            subtitle="Awaiting action"
            icon={<DeleteOutlineIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
        
        {/* Audit Summary */}
        <Box>
          <MetricsCard
            title="Audits"
            value={summaryData?.data.auditSummary.totalAuditsThisMonth.toString() || '0'}
            subtitle="Created this month"
            icon={<AssignmentTurnedInIcon />}
            color="info"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Pending Audits"
            value={summaryData?.data.auditSummary.pendingAudits.toString() || '0'}
            subtitle="Awaiting action"
            icon={<AssignmentTurnedInIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
        
        {/* Workflow Summary */}
        <Box>
          <MetricsCard
            title="Workflow Approved"
            value={summaryData?.data.workflowSummary.approvedThisMonth.toString() || '0'}
            subtitle="this month"
            icon={<CheckCircleOutlineIcon />}
            color="success"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Pending Workflow Approvals"
            value={summaryData?.data.workflowSummary.pendingApprovals.toString() || '0'}
            subtitle="Awaiting action"
            icon={<PendingActionsIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
        
        {/* Activity Summary */}
        <Box>
          <MetricsCard
            title="Pending Activities"
            value={summaryData?.data.activitySummary.pendingActivities.toString() || '0'}
            subtitle="Awaiting action"
            icon={<EventNoteIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
      </Box>
    </Box>
  );
};

export default DashboardMetricsContainer;
```

### User Flows

#### Viewing Dashboard Metrics

1. User navigates to the dashboard
2. System displays loading indicator
3. System loads all metric cards with current data
4. User can see at a glance:
   - Total assets count
   - Assets created this month
   - Transfers created this month
   - Disposals created this month
   - Workflow approvals this month
   - Pending workflow approvals
   - Pending audits
   - Pending activities
5. User can refresh all metrics with a single action

## Dependencies & Assumptions

### Prerequisites

- Asset management system with asset creation, transfer, disposal, and audit data
- Proper timestamps for all entity creation and status changes
- User permission system to verify "View Dashboard" permission

### Cross-Team Needs

- UX team should provide mockups for metric card designs
- Backend team needs to implement efficient data aggregation queries
- Data team needs to ensure proper indexing for performance optimization