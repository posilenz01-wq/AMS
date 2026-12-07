# Dashboard Visualization Framework Tasks

This document outlines the implementation tasks for the Dashboard Visualization Framework features based on the user stories in [visualization-framework.md](../../user_stories/dashboard-reporting/visualization-framework.md).

## Backend Tasks

### API Endpoints

#### 1. Dashboard Configuration API

- **GET /api/v1/dashboard/config**
  - **Purpose**: Retrieve dashboard configuration based on user permissions
  - **Request Parameters**: None (uses authenticated user context)
  - **Response Schema**:
    ```json
    {
      "allowedCharts": ["assetStatus", "activitySLA", "disposalMetrics", "transferMetrics"],
      "refreshInterval": 300,
      "defaultLayout": "grid",
      "userPreferences": {
        "layout": "grid",
        "visibleCharts": ["assetStatus", "activitySLA"]
      }
    }
    ```

#### 2. Chart Data API

- **GET /api/v1/dashboard/charts/:chartType**
  - **Purpose**: Retrieve data for a specific chart type
  - **Request Parameters**:
    - `chartType` (path): Type of chart (e.g., "assetStatus", "activitySLA")
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**: Varies by chart type, but generally follows:
    ```json
    {
      "chartType": "assetStatus",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        { "label": "Active", "value": 1250 },
        { "label": "Maintenance", "value": 83 },
        { "label": "Retired", "value": 142 }
      ]
    }
    ```

#### 3. Dashboard Export API

- **GET /api/v1/dashboard/export**
  - **Purpose**: Generate exportable version of dashboard or specific chart
  - **Request Parameters**:
    - `format` (query): Export format ("png", "jpg", "pdf", "csv", "excel")
    - `chartId` (query, optional): Specific chart ID to export (omit for full dashboard)
  - **Response**: Binary file with appropriate Content-Type header

### Database Changes

#### 1. User Dashboard Preferences Table

```sql
CREATE TABLE user_dashboard_preferences (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  layout_type VARCHAR(50) NOT NULL DEFAULT 'grid',
  visible_charts JSONB NOT NULL DEFAULT '[]',
  refresh_interval INTEGER NOT NULL DEFAULT 300,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id)
);
```

#### 2. Dashboard Chart Configuration Table

```sql
CREATE TABLE dashboard_chart_config (
  id SERIAL PRIMARY KEY,
  chart_type VARCHAR(50) NOT NULL,
  display_name VARCHAR(100) NOT NULL,
  description TEXT,
  required_permission VARCHAR(100) NOT NULL,
  default_visible BOOLEAN NOT NULL DEFAULT true,
  chart_order INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(chart_type)
);
```

### Business Logic

#### 1. Permission-Based Chart Visibility

```python
def get_visible_charts_for_user(user_id):
    # Get user permissions
    user_permissions = get_user_permissions(user_id)
    
    # Get all available charts
    all_charts = DashboardChartConfig.objects.all()
    
    # Filter charts based on permissions
    visible_charts = []
    for chart in all_charts:
        if chart.required_permission in user_permissions:
            visible_charts.append({
                'chartType': chart.chart_type,
                'displayName': chart.display_name,
                'description': chart.description,
                'order': chart.chart_order
            })
    
    # Get user preferences
    user_prefs = UserDashboardPreferences.objects.filter(user_id=user_id).first()
    
    # Apply user preferences if available
    if user_prefs and user_prefs.visible_charts:
        # Filter visible_charts based on user preferences
        preferred_chart_types = set(user_prefs.visible_charts)
        visible_charts = [c for c in visible_charts if c['chartType'] in preferred_chart_types]
    
    return visible_charts
```

#### 2. Chart Data Aggregation

```python
def get_chart_data(chart_type, filters=None, user_id=None):
    # Verify user has permission for this chart
    if user_id and not user_has_permission_for_chart(user_id, chart_type):
        raise PermissionDenied("User does not have permission to view this chart")
    
    # Get data based on chart type
    if chart_type == "assetStatus":
        return get_asset_status_data(filters)
    elif chart_type == "activitySLA":
        return get_activity_sla_data(filters)
    elif chart_type == "disposalMetrics":
        return get_disposal_metrics_data(filters)
    elif chart_type == "transferMetrics":
        return get_transfer_metrics_data(filters)
    else:
        raise ValueError(f"Unknown chart type: {chart_type}")
```

## Frontend Tasks

### UI Components

``` Already compoenent availbale need to redesign this as per the requirements
frontend/src/pages/Dashboard/Dashboard.tsx
```

#### 1. Dashboard Container Component

- Create a responsive container for the dashboard that handles layout switching
- Implement grid and list layout options
- Support desktop and mobile views with appropriate layout adjustments
- Handle empty state when no charts are available to the user

#### 2. Chart Component

- Create a reusable chart component that can render different chart types
- Support bar charts, pie/donut charts, line charts, and data tables
- Implement tooltips for data point details
- Add loading, error, and empty states
- Ensure consistent styling across all chart types

#### 3. Dashboard Controls

- Implement manual refresh button
- Add timestamp display showing last data update
- Create export controls for individual charts and full dashboard
- Add help/documentation access buttons

### API Calls

#### 1. Dashboard Configuration Service

```typescript
// dashboard.service.ts
export class DashboardService {
  constructor(private http: HttpClient) {}
  
  getDashboardConfig(): Observable<DashboardConfig> {
    return this.http.get<DashboardConfig>('/api/v1/dashboard/config');
  }
  
  getChartData(chartType: string, filters?: any): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>(`/api/v1/dashboard/charts/${chartType}`, { params });
  }
  
  exportChart(chartId: string, format: string): Observable<Blob> {
    const params = new HttpParams()
      .set('format', format)
      .set('chartId', chartId);
    
    return this.http.get('/api/v1/dashboard/export', {
      params,
      responseType: 'blob'
    });
  }
  
  exportDashboard(format: string): Observable<Blob> {
    const params = new HttpParams().set('format', format);
    
    return this.http.get('/api/v1/dashboard/export', {
      params,
      responseType: 'blob'
    });
  }
}
```

#### 2. Auto-Refresh Implementation

```typescript
// dashboard.component.ts
export class DashboardComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  dashboardConfig: DashboardConfig;
  charts: ChartData[] = [];
  
  constructor(private dashboardService: DashboardService) {}
  
  ngOnInit() {
    this.loadDashboardConfig();
  }
  
  loadDashboardConfig() {
    this.dashboardService.getDashboardConfig().subscribe(
      config => {
        this.dashboardConfig = config;
        this.loadChartData();
        this.setupAutoRefresh();
      },
      error => {
        console.error('Failed to load dashboard config', error);
      }
    );
  }
  
  loadChartData() {
    this.charts = [];
    
    if (this.dashboardConfig && this.dashboardConfig.allowedCharts) {
      for (const chartType of this.dashboardConfig.allowedCharts) {
        this.dashboardService.getChartData(chartType).subscribe(
          data => {
            this.charts.push(data);
          },
          error => {
            console.error(`Failed to load chart data for ${chartType}`, error);
          }
        );
      }
    }
  }
  
  setupAutoRefresh() {
    // Cancel any existing subscription
    if (this.refreshSubscription) {
      this.refreshSubscription.unsubscribe();
    }
    
    // Set up new refresh interval
    const refreshInterval = (this.dashboardConfig.refreshInterval || 300) * 1000; // Convert to ms
    this.refreshSubscription = interval(refreshInterval).subscribe(() => {
      this.loadChartData();
    });
  }
  
  manualRefresh() {
    this.loadChartData();
  }
  
  ngOnDestroy() {
    if (this.refreshSubscription) {
      this.refreshSubscription.unsubscribe();
    }
  }
}
```

### User Flows

#### 1. Dashboard Initial Load

1. User navigates to dashboard page
2. System fetches dashboard configuration based on user permissions
3. System displays loading indicators for each chart section
4. System fetches data for each allowed chart type
5. Charts are rendered as data becomes available
6. Last updated timestamp is displayed
7. Auto-refresh is configured based on settings

#### 2. Chart Export Flow

1. User clicks export button on a specific chart
2. System displays export format options (PNG, JPG, PDF, CSV, Excel)
3. User selects desired format
4. System shows loading indicator
5. System generates export file and triggers download
6. System displays success or error message

#### 3. Error Handling

1. If API calls fail, display appropriate error messages in each chart area
2. Implement retry logic for failed data fetches
3. Show partial dashboard if only some charts fail to load
4. Provide refresh button to retry failed operations

## Dependencies & Assumptions

### Prerequisites

- User authentication and permission system must be in place
- Asset, activity, disposal, and transfer data APIs must be available
- Chart rendering library must be selected and integrated (e.g., Chart.js, D3.js, or Highcharts)

### Cross-Team Needs

- UX team should provide mockups for dashboard layout and chart designs
- Backend team needs to implement data aggregation queries for efficient chart data retrieval
- DevOps team needs to ensure adequate caching for dashboard API endpoints to handle high traffic