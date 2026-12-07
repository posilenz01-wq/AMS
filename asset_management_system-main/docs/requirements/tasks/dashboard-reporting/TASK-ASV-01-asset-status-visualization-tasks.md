# Asset Status Visualization Tasks

This document outlines the implementation tasks for the Asset Status Visualization features based on the user stories in [asset-status-visualization.md](../../user_stories/dashboard-reporting/asset-status-visualization.md).

## Backend Tasks

### API Endpoints

#### 1. Asset Status Distribution API

- **GET /api/v1/dashboard/charts/asset-status**
  - **Purpose**: Retrieve asset count by status
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria (department, asset type, date range, value range)
  - **Response Schema**:
    ```json
    {
      "chartType": "assetStatus",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        { "label": "Active", "value": 1250, "color": "#4CAF50" },
        { "label": "Maintenance", "value": 83, "color": "#FFC107" },
        { "label": "Retired", "value": 142, "color": "#9E9E9E" },
        { "label": "Lost", "value": 12, "color": "#F44336" }
      ]
    }
    ```

#### 2. Asset Condition Distribution API

- **GET /api/v1/dashboard/charts/asset-condition**
  - **Purpose**: Retrieve asset count by condition
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "assetCondition",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        { "label": "Excellent", "value": 850, "color": "#4CAF50" },
        { "label": "Good", "value": 420, "color": "#8BC34A" },
        { "label": "Fair", "value": 156, "color": "#FFC107" },
        { "label": "Poor", "value": 49, "color": "#FF9800" },
        { "label": "Critical", "value": 12, "color": "#F44336" }
      ]
    }
    ```

#### 3. Asset Location Distribution API

- **GET /api/v1/dashboard/charts/asset-location**
  - **Purpose**: Retrieve asset count by location
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `limit` (query, optional): Limit number of locations returned (default: top 10)
  - **Response Schema**:
    ```json
    {
      "chartType": "assetLocation",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        { "label": "Headquarters", "value": 450 },
        { "label": "Manufacturing Plant A", "value": 320 },
        { "label": "Distribution Center", "value": 280 },
        { "label": "Regional Office North", "value": 175 },
        { "label": "Regional Office South", "value": 162 }
      ],
      "totalLocations": 15,
      "totalAssetsIncluded": 1387,
      "totalAssetsExcluded": 100
    }
    ```

#### 4. Asset Category Distribution API

- **GET /api/v1/dashboard/charts/asset-category**
  - **Purpose**: Retrieve asset count by category
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `limit` (query, optional): Limit number of categories returned (default: top 10)
  - **Response Schema**:
    ```json
    {
      "chartType": "assetCategory",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        { "label": "IT Equipment", "value": 580 },
        { "label": "Office Furniture", "value": 320 },
        { "label": "Vehicles", "value": 45 },
        { "label": "Manufacturing Equipment", "value": 210 },
        { "label": "Medical Devices", "value": 125 }
      ],
      "totalCategories": 12,
      "totalAssetsIncluded": 1280,
      "totalAssetsExcluded": 207
    }
    ```

#### 5. Asset Status Trend API

- **GET /api/v1/dashboard/charts/asset-status-trend**
  - **Purpose**: Retrieve historical asset status distribution
  - **Request Parameters**:
    - `period` (query): Time period ("monthly", "quarterly", "yearly")
    - `timeRange` (query, optional): Number of periods to include (default: 12 for monthly, 8 for quarterly, 5 for yearly)
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "assetStatusTrend",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "monthly",
      "data": [
        {
          "date": "2025-01",
          "statuses": [
            { "label": "Active", "value": 1180 },
            { "label": "Maintenance", "value": 75 },
            { "label": "Retired", "value": 120 },
            { "label": "Lost", "value": 8 }
          ]
        },
        {
          "date": "2025-02",
          "statuses": [
            { "label": "Active", "value": 1210 },
            { "label": "Maintenance", "value": 82 },
            { "label": "Retired", "value": 125 },
            { "label": "Lost", "value": 10 }
          ]
        }
        // Additional months...
      ],
      "milestones": [
        {
          "date": "2025-03",
          "description": "New asset tagging system implemented"
        }
      ]
    }
    ```

### Implementation Approach

For the asset status visualization, we'll leverage the existing Asset model and its relationships to retrieve the necessary data. This approach is more efficient than creating separate history tables, as it uses the existing data model and avoids data duplication.

#### Key Implementation Points:

1. **Asset Status Distribution**: Query the Asset model, grouping by asset_status to get counts
2. **Asset Condition Distribution**: Query the Asset model, grouping by asset_condition to get counts
3. **Asset Location Distribution**: Query the Asset model, grouping by location to get counts
4. **Asset Category Distribution**: Query the Asset model, grouping by asset_category to get counts
5. **Asset Status Trend**: For historical trends, we'll use the Asset model's created_at and updated_at fields to determine status at different points in time

This implementation approach provides all the required visualization capabilities while maintaining a clean and maintainable codebase.

### Business Logic

The implementation uses Django's ORM for efficient data retrieval and aggregation:

#### 1. Asset Status Distribution

```python
def get_asset_status_data(self, filters=None):
    """
    Get asset status distribution data.
    """
    # Start with base query
    query = Asset.objects.filter(is_active=True)
    
    # Apply filters if provided
    if filters:
        if 'department_id' in filters:
            query = query.filter(department_id=filters['department_id'])
        
        if 'asset_type_id' in filters:
            query = query.filter(asset_type_id=filters['asset_type_id'])
        
        if 'acquisition_date_from' in filters:
            query = query.filter(purchase_date__gte=filters['acquisition_date_from'])
        
        if 'acquisition_date_to' in filters:
            query = query.filter(purchase_date__lte=filters['acquisition_date_to'])
        
        if 'value_from' in filters:
            query = query.filter(purchase_value__gte=filters['value_from'])
        
        if 'value_to' in filters:
            query = query.filter(purchase_value__lte=filters['value_to'])
    
    # Get asset counts by status
    status_counts = query.values(
        'asset_status__name'
    ).annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Format data for chart with appropriate colors
    chart_data = []
    for item in status_counts:
        status_name = item['asset_status__name'] or 'Unassigned'
        
        # Format and add color information
        formatted_status = format_status_name(status_name)
        color = get_status_color(formatted_status)
        
        chart_data.append({
            'label': formatted_status,
            'value': item['count'],
            'color': color
        })
    
    return chart_data
```

#### 2. Asset Status Trend Analysis

```python
def get_asset_status_trend_data(self, filters=None):
    """
    Get asset status trend data.
    """
    # Get period and time range parameters
    period = filters.get('period', 'monthly')
    time_range = get_time_range_for_period(period, filters)
    
    # Generate date series for the requested period
    date_series = generate_date_series(period, time_range)
    
    # For each period, get the status counts
    for period_entry in date_series:
        start_date, end_date = get_date_range_for_period_entry(period_entry['date'], period)
        
        # Get status counts for this period
        status_counts = self._get_status_counts_for_period(start_date, end_date, filters)
        period_entry['statuses'] = status_counts
    
    # Add milestone data if available
    milestones = get_milestone_data(period, time_range)
    
    return {
        'period': period,
        'data': date_series,
        'milestones': milestones
    }
```

## Frontend Tasks

### UI Components

#### 1. Asset Status Distribution Chart Component

- Create a component to display asset status distribution as a pie/donut chart
- Implement color coding based on status colors from the API
- Add tooltips showing status name and count when hovering over chart segments
- Include a legend with status names, colors, and counts
- Support switching between pie chart and bar chart views

#### 2. Asset Condition Distribution Chart Component

- Create a component to display asset condition distribution as a pie/donut chart
- Implement color coding based on condition severity (green for excellent, red for critical)
- Add tooltips showing condition name and count when hovering over chart segments
- Include a legend with condition names, colors, and counts
- Support switching between pie chart and bar chart views

#### 3. Asset Location Distribution Chart Component

- Create a component to display asset location distribution as a bar chart
- Implement sorting options (alphabetical, count ascending, count descending)
- Add tooltips showing location name and count when hovering over bars
- Include pagination or scrolling for locations beyond the display limit
- Support switching between bar chart and map view if geographical data is available

#### 4. Asset Category Distribution Chart Component

- Create a component to display asset category distribution as a pie/donut chart
- Add tooltips showing category name and count when hovering over chart segments
- Include a legend with category names and counts
- Support switching between pie chart and bar chart views
- Implement sorting options for bar chart view

#### 5. Asset Status Trend Chart Component

- **Note: This component will be implemented in a future phase**
- Create a component to display asset status trends as a line or stacked area chart
- Implement time period selection (monthly, quarterly, yearly)
- Add tooltips showing detailed breakdown when hovering over data points
- Include milestone markers on the timeline with tooltips explaining significant events
- Support toggling visibility of individual status lines/areas

#### 6. Asset Status Filter Component

- Create a reusable filter component for asset status visualizations
- Implement filter controls for department, asset type, acquisition date range, and value range
- Add clear filters button and saved filter functionality
- Display active filter indicators
- Ensure filters apply to all asset status charts simultaneously

### API Calls

#### 1. Asset Status Visualization Service

```typescript
// asset-status.service.ts
export class AssetStatusService {
  constructor(private http: HttpClient) {}
  
  getAssetStatusDistribution(filters?: AssetFilters): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/asset-status', { params });
  }
  
  getAssetConditionDistribution(filters?: AssetFilters): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/asset-condition', { params });
  }
  
  getAssetLocationDistribution(filters?: AssetFilters, limit?: number): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (limit) {
      params = params.set('limit', limit.toString());
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/asset-location', { params });
  }
  
  getAssetCategoryDistribution(filters?: AssetFilters, limit?: number): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (limit) {
      params = params.set('limit', limit.toString());
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/asset-category', { params });
  }
  
  getAssetStatusTrend(period: string, timeRange?: number, filters?: AssetFilters): Observable<TrendChartData> {
    let params = new HttpParams()
      .set('period', period);
    
    if (timeRange) {
      params = params.set('timeRange', timeRange.toString());
    }
    
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    
    return this.http.get<TrendChartData>('/api/v1/dashboard/charts/asset-status-trend', { params });
  }
}
```

#### 2. Asset Status Dashboard Component

```typescript
// asset-status-dashboard.component.ts
export class AssetStatusDashboardComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  
  statusDistribution: ChartData;
  conditionDistribution: ChartData;
  locationDistribution: ChartData;
  categoryDistribution: ChartData;
  statusTrend: TrendChartData;
  
  filters: AssetFilters = {};
  isLoading = {
    status: false,
    condition: false,
    location: false,
    category: false,
    trend: false
  };
  
  constructor(private assetStatusService: AssetStatusService) {}
  
  ngOnInit() {
    this.loadAllCharts();
    this.setupAutoRefresh();
  }
  
  loadAllCharts() {
    this.loadStatusDistribution();
    this.loadConditionDistribution();
    this.loadLocationDistribution();
    this.loadCategoryDistribution();
    this.loadStatusTrend('monthly');
  }
  
  loadStatusDistribution() {
    this.isLoading.status = true;
    this.assetStatusService.getAssetStatusDistribution(this.filters).subscribe(
      data => {
        this.statusDistribution = data;
        this.isLoading.status = false;
      },
      error => {
        console.error('Failed to load status distribution', error);
        this.isLoading.status = false;
      }
    );
  }
  
  // Similar methods for other chart types...
  
  applyFilters(filters: AssetFilters) {
    this.filters = filters;
    this.loadAllCharts();
  }
  
  clearFilters() {
    this.filters = {};
    this.loadAllCharts();
  }
  
  setupAutoRefresh() {
    // Set up refresh interval (e.g., every 5 minutes)
    this.refreshSubscription = interval(300000).subscribe(() => {
      this.loadAllCharts();
    });
  }
  
  ngOnDestroy() {
    if (this.refreshSubscription) {
      this.refreshSubscription.unsubscribe();
    }
  }
}
```

### User Flows

#### 1. Viewing Asset Status Distribution

1. User navigates to the asset status dashboard
2. System displays loading indicators for each chart
3. System loads default asset status distribution chart
4. User can toggle between pie chart and bar chart views
5. User can hover over chart segments to see detailed information
6. User can click on a segment to filter other charts by that status

#### 2. Filtering Asset Status Charts

1. User clicks on filter controls
2. System displays filter options (department, asset type, date range, value range)
3. User selects desired filters
4. System shows loading indicators on all charts
5. System updates all charts with filtered data
6. System displays active filter indicators
7. User can clear all filters with a single action

#### 3. Analyzing Asset Status Trends

1. User navigates to the trend analysis section
2. System loads default monthly trend data
3. User can select different time periods (monthly, quarterly, yearly)
4. System updates trend chart with selected period data
5. User can hover over data points to see detailed breakdown
6. User can toggle visibility of individual status lines
7. User can view milestone markers and explanations

## Dependencies & Assumptions

### Prerequisites

- Asset management system with status, condition, location, and category data
- Historical asset data for trend analysis
- User permission system to verify "View Assets" permission

### Cross-Team Needs

- UX team should provide mockups for chart designs and filter controls
- Backend team needs to implement efficient data aggregation queries
- Data team needs to set up the monthly snapshot process for historical trend data