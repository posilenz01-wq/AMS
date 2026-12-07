# Asset Transfer Visualization Tasks

This document outlines the implementation tasks for the Asset Transfer Visualization features based on the user stories in [asset-transfer-visualization.md](../../user_stories/dashboard-reporting/asset-transfer-visualization.md).

## Backend Tasks

### API Endpoints

#### 1. Monthly Asset Transfer API

- **GET /api/v1/dashboard/charts/monthly-transfers**
  - **Purpose**: Retrieve monthly counts of asset transfers
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria (date range, asset category, locations, departments)
  - **Response Schema**:
    ```json
    {
      "chartType": "monthlyTransfers",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        {
          "month": "2025-01",
          "count": 42
        },
        {
          "month": "2025-02",
          "count": 38
        }
        // Additional months...
      ]
    }
    ```

#### 2. Transfer by Location Analysis API

- **GET /api/v1/dashboard/charts/transfer-locations**
  - **Purpose**: Retrieve breakdown of transfers by source and destination locations
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
    - `limit` (query, optional): Limit number of location pairs returned (default: top 10)
  - **Response Schema**:
    ```json
    {
      "chartType": "transferLocations",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "data": [
        {
          "sourceLocation": "Headquarters",
          "destinationLocation": "Manufacturing Plant A",
          "count": 28,
          "percentage": 12.4
        },
        {
          "sourceLocation": "Distribution Center",
          "destinationLocation": "Regional Office North",
          "count": 23,
          "percentage": 10.2
        }
        // Additional location pairs...
      ],
      "topSourceLocations": [
        { "location": "Headquarters", "count": 85 },
        { "location": "Distribution Center", "count": 62 }
      ],
      "topDestinationLocations": [
        { "location": "Manufacturing Plant A", "count": 72 },
        { "location": "Regional Office North", "count": 58 }
      ]
    }
    ```

#### 3. Transfer Volume by Asset Category API

- **GET /api/v1/dashboard/charts/transfer-by-category**
  - **Purpose**: Retrieve breakdown of transfers by asset category
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "transferByCategory",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "data": [
        {
          "category": "IT Equipment",
          "count": 105,
          "percentage": 46.7
        },
        {
          "category": "Office Furniture",
          "count": 58,
          "percentage": 25.8
        },
        {
          "category": "Manufacturing Equipment",
          "count": 32,
          "percentage": 14.2
        }
        // Additional categories...
      ]
    }
    ```

#### 4. Transfer Reason Analysis API

- **GET /api/v1/dashboard/charts/transfer-reasons**
  - **Purpose**: Retrieve breakdown of transfers by reason
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "transferReasons",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "data": [
        {
          "reason": "Department Relocation",
          "count": 87,
          "percentage": 38.7
        },
        {
          "reason": "Employee Transfer",
          "count": 65,
          "percentage": 28.9
        },
        {
          "reason": "Resource Optimization",
          "count": 42,
          "percentage": 18.7
        }
        // Additional reasons...
      ]
    }
    ```

#### 5. Transfer Workflow Status API

- **GET /api/v1/dashboard/charts/transfer-workflow-status**
  - **Purpose**: Retrieve counts of transfer requests by workflow status
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "transferWorkflowStatus",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        {
          "status": "Pending Approval",
          "count": 18,
          "percentage": 24.0,
          "overdue": 3
        },
        {
          "status": "Approved",
          "count": 12,
          "percentage": 16.0,
          "overdue": 0
        },
        {
          "status": "In Transit",
          "count": 25,
          "percentage": 33.3,
          "overdue": 2
        },
        {
          "status": "Completed",
          "count": 20,
          "percentage": 26.7,
          "overdue": 0
        }
      ],
      "totalPending": 55,
      "totalCompleted": 20,
      "totalOverdue": 5
    }
    ```

#### 6. Transfer Trend Analysis API

- **GET /api/v1/dashboard/charts/transfer-trend**
  - **Purpose**: Retrieve transfer trends over time
  - **Request Parameters**:
    - `period` (query): Time period ("monthly", "quarterly", "yearly")
    - `timeRange` (query, optional): Number of periods to include (default: 12 for monthly, 8 for quarterly, 5 for yearly)
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "transferTrend",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "monthly",
      "data": [
        {
          "date": "2025-01",
          "count": 42,
          "previousYearCount": 35
        },
        {
          "date": "2025-02",
          "count": 38,
          "previousYearCount": 32
        }
        // Additional periods...
      ],
      "trendDirection": "increasing",
      "yearOverYearChange": 15.2,
      "milestones": [
        {
          "date": "2025-03",
          "description": "New transfer policy implemented"
        }
      ]
    }
    ```

### Database Changes

#### 1. Transfer Tracking Table

```sql
CREATE TABLE transfer_tracking (
  id SERIAL PRIMARY KEY,
  transfer_id INTEGER NOT NULL REFERENCES asset_transfers(id),
  asset_id INTEGER NOT NULL REFERENCES assets(id),
  category_id INTEGER REFERENCES asset_categories(id),
  reason_id INTEGER REFERENCES transfer_reasons(id),
  source_location_id INTEGER NOT NULL REFERENCES locations(id),
  destination_location_id INTEGER NOT NULL REFERENCES locations(id),
  source_department_id INTEGER REFERENCES departments(id),
  destination_department_id INTEGER REFERENCES departments(id),
  transfer_date DATE,
  request_date DATE NOT NULL,
  status_id INTEGER NOT NULL REFERENCES workflow_statuses(id),
  is_overdue BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_transfer_tracking_transfer_id ON transfer_tracking(transfer_id);
CREATE INDEX idx_transfer_tracking_transfer_date ON transfer_tracking(transfer_date);
CREATE INDEX idx_transfer_tracking_request_date ON transfer_tracking(request_date);
CREATE INDEX idx_transfer_tracking_status_id ON transfer_tracking(status_id);
```

#### 2. Transfer Monthly Snapshot Table (for trend analysis)

```sql
CREATE TABLE transfer_monthly_snapshots (
  id SERIAL PRIMARY KEY,
  snapshot_date DATE NOT NULL,
  reason_id INTEGER REFERENCES transfer_reasons(id),
  category_id INTEGER REFERENCES asset_categories(id),
  source_location_id INTEGER REFERENCES locations(id),
  destination_location_id INTEGER REFERENCES locations(id),
  source_department_id INTEGER REFERENCES departments(id),
  destination_department_id INTEGER REFERENCES departments(id),
  status_id INTEGER REFERENCES workflow_statuses(id),
  transfer_count INTEGER NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(snapshot_date, reason_id, category_id, source_location_id, destination_location_id, source_department_id, destination_department_id, status_id)
);

CREATE INDEX idx_transfer_monthly_snapshots_date ON transfer_monthly_snapshots(snapshot_date);
```

### Business Logic

#### 1. Monthly Transfer Count Query

```python
def get_monthly_transfer_count(filters=None, months=12):
    """Get monthly transfer counts for the last N months"""
    # Calculate date range
    end_date = datetime.now().date().replace(day=1)  # First day of current month
    start_date = (end_date - relativedelta(months=months-1)).replace(day=1)  # First day of start month
    
    # Base query
    query = """
        SELECT 
            TO_CHAR(transfer_date, 'YYYY-MM') as month,
            COUNT(DISTINCT transfer_id) as transfer_count
        FROM 
            transfer_tracking
        WHERE 
            transfer_date IS NOT NULL AND
            transfer_date >= %s AND
            transfer_date < %s
    """
    
    params = [start_date, end_date + relativedelta(months=1)]
    
    # Apply filters if provided
    if filters:
        if 'category_id' in filters:
            query += " AND category_id = %s"
            params.append(filters['category_id'])
        
        if 'reason_id' in filters:
            query += " AND reason_id = %s"
            params.append(filters['reason_id'])
        
        if 'source_location_id' in filters:
            query += " AND source_location_id = %s"
            params.append(filters['source_location_id'])
        
        if 'destination_location_id' in filters:
            query += " AND destination_location_id = %s"
            params.append(filters['destination_location_id'])
        
        if 'source_department_id' in filters:
            query += " AND source_department_id = %s"
            params.append(filters['source_department_id'])
        
        if 'destination_department_id' in filters:
            query += " AND destination_department_id = %s"
            params.append(filters['destination_department_id'])
    
    # Group by month and order
    query += """
        GROUP BY 
            month
        ORDER BY 
            month
    """
    
    # Execute query
    cursor = connection.cursor()
    cursor.execute(query, params)
    
    # Process results
    results = []
    for row in cursor.fetchall():
        month, count = row
        results.append({
            'month': month,
            'count': count
        })
    
    # Fill in missing months with zero values
    all_months = []
    current_date = start_date
    while current_date < end_date + relativedelta(months=1):
        month_str = current_date.strftime('%Y-%m')
        all_months.append(month_str)
        current_date += relativedelta(months=1)
    
    result_dict = {item['month']: item for item in results}
    
    complete_results = []
    for month in all_months:
        if month in result_dict:
            complete_results.append(result_dict[month])
        else:
            complete_results.append({
                'month': month,
                'count': 0
            })
    
    return {
        'chartType': 'monthlyTransfers',
        'lastUpdated': datetime.now().isoformat(),
        'data': complete_results
    }
```

#### 2. Transfer Location Analysis

```python
def get_transfer_location_analysis(filters=None, period='last_12_months', limit=10):
    """Get transfer location analysis for the specified period"""
    # Determine date range based on period
    end_date = datetime.now().date()
    
    if period == 'last_12_months':
        start_date = end_date - relativedelta(months=12)
    elif period == 'last_quarter':
        start_date = end_date - relativedelta(months=3)
    elif period == 'year_to_date':
        start_date = datetime(end_date.year, 1, 1).date()
    elif period == 'last_year':
        start_date = datetime(end_date.year - 1, 1, 1).date()
        end_date = datetime(end_date.year - 1, 12, 31).date()
    else:
        # Default to last 12 months
        start_date = end_date - relativedelta(months=12)
    
    # Base query for location pairs
    pairs_query = """
        SELECT 
            sl.name as source_location,
            dl.name as destination_location,
            COUNT(DISTINCT tt.transfer_id) as transfer_count
        FROM 
            transfer_tracking tt
        JOIN
            locations sl ON tt.source_location_id = sl.id
        JOIN
            locations dl ON tt.destination_location_id = dl.id
        WHERE 
            tt.transfer_date IS NOT NULL AND
            tt.transfer_date >= %s AND
            tt.transfer_date <= %s
    """
    
    params = [start_date, end_date]
    
    # Apply filters if provided
    if filters:
        # Similar filter logic as in get_monthly_transfer_count
        pass
    
    # Group by locations and order by count
    pairs_query += """
        GROUP BY 
            sl.name, dl.name
        ORDER BY 
            transfer_count DESC
        LIMIT %s
    """
    
    params.append(limit)
    
    # Execute query
    cursor = connection.cursor()
    cursor.execute(pairs_query, params)
    
    # Process results
    pairs_results = []
    total_transfers = 0
    
    for row in cursor.fetchall():
        source, destination, count = row
        total_transfers += count
        pairs_results.append({
            'sourceLocation': source,
            'destinationLocation': destination,
            'count': count,
            'percentage': 0  # Will calculate after getting total
        })
    
    # Calculate percentages
    for item in pairs_results:
        if total_transfers > 0:
            item['percentage'] = round((item['count'] / total_transfers) * 100, 1)
    
    # Query for top source locations
    source_query = """
        SELECT 
            l.name as location_name,
            COUNT(DISTINCT tt.transfer_id) as transfer_count
        FROM 
            transfer_tracking tt
        JOIN
            locations l ON tt.source_location_id = l.id
        WHERE 
            tt.transfer_date IS NOT NULL AND
            tt.transfer_date >= %s AND
            tt.transfer_date <= %s
        GROUP BY 
            l.name
        ORDER BY 
            transfer_count DESC
        LIMIT 5
    """
    
    cursor.execute(source_query, [start_date, end_date])
    source_results = [{'location': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    # Query for top destination locations
    dest_query = """
        SELECT 
            l.name as location_name,
            COUNT(DISTINCT tt.transfer_id) as transfer_count
        FROM 
            transfer_tracking tt
        JOIN
            locations l ON tt.destination_location_id = l.id
        WHERE 
            tt.transfer_date IS NOT NULL AND
            tt.transfer_date >= %s AND
            tt.transfer_date <= %s
        GROUP BY 
            l.name
        ORDER BY 
            transfer_count DESC
        LIMIT 5
    """
    
    cursor.execute(dest_query, [start_date, end_date])
    dest_results = [{'location': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    return {
        'chartType': 'transferLocations',
        'lastUpdated': datetime.now().isoformat(),
        'period': period,
        'data': pairs_results,
        'topSourceLocations': source_results,
        'topDestinationLocations': dest_results
    }
```

#### 3. Transfer Workflow Status Analysis

```python
def get_transfer_workflow_status(filters=None):
    """Get current transfer workflow status counts"""
    # Base query
    query = """
        SELECT 
            ws.name as status_name,
            COUNT(DISTINCT tt.transfer_id) as transfer_count,
            COUNT(DISTINCT tt.transfer_id) FILTER (WHERE tt.is_overdue = TRUE) as overdue_count
        FROM 
            transfer_tracking tt
        JOIN
            workflow_statuses ws ON tt.status_id = ws.id
        WHERE 
            tt.status_id NOT IN (SELECT id FROM workflow_statuses WHERE name IN ('Cancelled', 'Rejected'))
    """
    
    params = []
    
    # Apply filters if provided
    if filters:
        # Similar filter logic as in previous methods
        pass
    
    # Group by status and order
    query += """
        GROUP BY 
            ws.name, ws.display_order
        ORDER BY 
            ws.display_order
    """
    
    # Execute query
    cursor = connection.cursor()
    cursor.execute(query, params)
    
    # Process results
    results = []
    total_count = 0
    total_pending = 0
    total_completed = 0
    total_overdue = 0
    
    for row in cursor.fetchall():
        status, count, overdue = row
        total_count += count
        
        if status == 'Completed':
            total_completed += count
        else:
            total_pending += count
        
        total_overdue += overdue
        
        results.append({
            'status': status,
            'count': count,
            'overdue': overdue,
            'percentage': 0  # Will calculate after getting total
        })
    
    # Calculate percentages
    for item in results:
        if total_count > 0:
            item['percentage'] = round((item['count'] / total_count) * 100, 1)
    
    return {
        'chartType': 'transferWorkflowStatus',
        'lastUpdated': datetime.now().isoformat(),
        'data': results,
        'totalPending': total_pending,
        'totalCompleted': total_completed,
        'totalOverdue': total_overdue
    }
```

## Frontend Tasks

### UI Components

#### 1. Monthly Asset Transfer Chart Component

- Create a component to display monthly transfer counts as a bar chart
- Implement proper month formatting on the x-axis
- Add tooltips showing the exact count when hovering over bars
- Include a trend line option to visualize the overall direction
- Support zooming to focus on specific time periods

#### 2. Transfer Location Analysis Component

- Create a component to display transfer location data as a chord diagram or heat map
- Implement alternative view as a sorted bar chart for source-destination pairs
- Add tooltips showing detailed transfer counts between locations
- Include separate sections for top source and destination locations
- Support filtering by specific locations

#### 3. Transfer by Category Component

- Create a component to display transfer by category as a pie/donut chart
- Add tooltips showing category name, count, and percentage when hovering over segments
- Include a legend with category names, colors, and counts
- Support switching between pie chart and bar chart views
- Implement sorting options for bar chart view

#### 4. Transfer Reason Analysis Component

- Create a component to display transfer reasons as a pie/donut chart
- Add tooltips showing reason name, count, and percentage when hovering over segments
- Include a legend with reason names, colors, and counts
- Support switching between pie chart and bar chart views
- Implement sorting options for bar chart view

#### 5. Transfer Workflow Status Component

- Create a component to display workflow status as a horizontal progress bar or funnel chart
- Show counts and percentages for each workflow stage
- Highlight overdue transfers with distinct styling
- Include summary metrics for pending, completed, and overdue transfers
- Add tooltips with detailed information when hovering over chart elements

#### 6. Transfer Trend Analysis Component

- Create a component to display transfer trends as a line chart
- Implement time period selection (monthly, quarterly, yearly)
- Add year-over-year comparison option with dual lines
- Include milestone markers on the timeline with tooltips
- Display trend direction and percentage change prominently

#### 7. Transfer Filter Component

- Create a reusable filter component for transfer visualizations
- Implement filter controls for date range, asset category, locations, and departments
- Add clear filters button and saved filter functionality
- Display active filter indicators
- Ensure filters apply to all transfer charts simultaneously

### API Calls

#### 1. Asset Transfer Visualization Service

```typescript
// transfer-visualization.service.ts
export class TransferVisualizationService {
  constructor(private http: HttpClient) {}
  
  getMonthlyTransfers(filters?: TransferFilters): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/monthly-transfers', { params });
  }
  
  getTransferLocations(
    filters?: TransferFilters,
    period?: string,
    limit?: number
  ): Observable<LocationChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    if (limit) {
      params = params.set('limit', limit.toString());
    }
    return this.http.get<LocationChartData>('/api/v1/dashboard/charts/transfer-locations', { params });
  }
  
  getTransferByCategory(filters?: TransferFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/transfer-by-category', { params });
  }
  
  getTransferReasons(filters?: TransferFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/transfer-reasons', { params });
  }
  
  getTransferWorkflowStatus(filters?: TransferFilters): Observable<WorkflowStatusData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<WorkflowStatusData>('/api/v1/dashboard/charts/transfer-workflow-status', { params });
  }
  
  getTransferTrend(
    period: string,
    timeRange?: number,
    filters?: TransferFilters
  ): Observable<TrendChartData> {
    let params = new HttpParams()
      .set('period', period);
    
    if (timeRange) {
      params = params.set('timeRange', timeRange.toString());
    }
    
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    
    return this.http.get<TrendChartData>('/api/v1/dashboard/charts/transfer-trend', { params });
  }
}
```

#### 2. Transfer Dashboard Component

```typescript
// transfer-dashboard.component.ts
export class TransferDashboardComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  
  monthlyTransfers: ChartData;
  transferLocations: LocationChartData;
  transferByCategory: ChartData;
  transferReasons: ChartData;
  workflowStatus: WorkflowStatusData;
  transferTrend: TrendChartData;
  
  filters: TransferFilters = {};
  selectedPeriod = 'last_12_months';
  selectedTrendPeriod = 'monthly';
  locationLimit = 10;
  
  isLoading = {
    monthly: false,
    locations: false,
    category: false,
    reasons: false,
    workflow: false,
    trend: false
  };
  
  constructor(private transferService: TransferVisualizationService) {}
  
  ngOnInit() {
    this.loadAllCharts();
    this.setupAutoRefresh();
  }
  
  loadAllCharts() {
    this.loadMonthlyTransfers();
    this.loadTransferLocations();
    this.loadTransferByCategory();
    this.loadTransferReasons();
    this.loadWorkflowStatus();
    this.loadTransferTrend();
  }
  
  loadMonthlyTransfers() {
    this.isLoading.monthly = true;
    this.transferService.getMonthlyTransfers(this.filters).subscribe(
      data => {
        this.monthlyTransfers = data;
        this.isLoading.monthly = false;
      },
      error => {
        console.error('Failed to load monthly transfers', error);
        this.isLoading.monthly = false;
      }
    );
  }
  
  loadTransferLocations() {
    this.isLoading.locations = true;
    this.transferService.getTransferLocations(
      this.filters, 
      this.selectedPeriod,
      this.locationLimit
    ).subscribe(
      data => {
        this.transferLocations = data;
        this.isLoading.locations = false;
      },
      error => {
        console.error('Failed to load transfer locations', error);
        this.isLoading.locations = false;
      }
    );
  }
  
  // Similar methods for other chart types...
  
  applyFilters(filters: TransferFilters) {
    this.filters = filters;
    this.loadAllCharts();
  }
  
  changePeriod(period: string) {
    this.selectedPeriod = period;
    this.loadTransferLocations();
    this.loadTransferByCategory();
    this.loadTransferReasons();
  }
  
  changeTrendPeriod(period: string) {
    this.selectedTrendPeriod = period;
    this.loadTransferTrend();
  }
  
  changeLocationLimit(limit: number) {
    this.locationLimit = limit;
    this.loadTransferLocations();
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

#### 1. Viewing Monthly Transfer Trends

1. User navigates to the transfer dashboard
2. System displays loading indicators for each chart
3. System loads monthly transfer chart showing counts for the last 12 months
4. User can hover over bars to see exact transfer counts for each month
5. User can see the overall trend direction
6. User can filter the data by category, locations, or departments

#### 2. Analyzing Transfer Locations

1. User views the transfer location analysis chart
2. System displays a chord diagram or heat map showing transfer patterns between locations
3. User can hover over connections to see detailed counts
4. User can view separate rankings of top source and destination locations
5. User can switch to bar chart view for easier comparison
6. User can filter by specific locations to focus on particular transfer routes

#### 3. Monitoring Workflow Status

1. User navigates to the workflow status section
2. System loads current workflow status data showing counts for each stage
3. User can see summary metrics for pending, completed, and overdue transfers
4. System highlights overdue transfers with distinct styling
5. User can hover over chart elements to see detailed information
6. User can filter by department or location to focus on specific areas

#### 4. Comparing Year-over-Year Trends

1. User views the transfer trend analysis chart
2. System loads trend data with current and previous year comparison
3. User can see the percentage change year-over-year
4. User can select different time periods (monthly, quarterly, yearly)
5. User can hover over data points to see detailed comparison information
6. User can view milestone markers indicating significant events

## Dependencies & Assumptions

### Prerequisites

- Asset transfer system with location, category, and reason data
- Workflow management system for transfer status tracking
- Historical transfer data for trend analysis
- User permission system to verify "View Transfer history" permission

### Cross-Team Needs

- UX team should provide mockups for transfer visualization charts
- Backend team needs to implement workflow status tracking for transfers
- Operations team needs to provide requirements for location analysis
- Data team needs to ensure transfer history is properly maintained

## Database Design Recommendations

After analyzing the existing asset transfer models and the proposed new tables, here are recommendations regarding the database design:

### Existing Asset Transfer Models

The system currently has these models for asset transfers:

1. **AssetTransferRequest**
   - Tracks transfer requests for multiple assets
   - Contains source/destination locations and departments
   - Includes reason, status, workflow instance, and timestamps
   - Has a many-to-many relationship with assets

2. **AssetTransferHistory**
   - Records completed transfers for individual assets
   - Contains source/destination locations
   - Includes transfer date, reason, status, and department
   - Links to workflow instances

3. **AssetTransferDocument**
   - Stores documents related to transfers

### Recommendation for Transfer Tracking Table

**Recommendation: Not necessary - use existing models with modifications**

The proposed `transfer_tracking` table largely duplicates data already available in the existing models. Instead of creating a new table:

1. **Add missing fields to existing models:**
   - Add `is_overdue` flag to `AssetTransferRequest`
   - Ensure proper indexing on all query fields

2. **Use views for reporting:**
   - Create a database view that joins `AssetTransferRequest` and `AssetTransferHistory`
   - This view can provide the consolidated data needed for reporting without duplicating data

3. **Optimize queries:**
   - Modify the query examples in the Business Logic section to use the existing models
   - Use appropriate joins to retrieve category and other related information

### Recommendation for Transfer Monthly Snapshot Table

**Recommendation: Use materialized views instead of a new table**

Rather than creating a new physical table for monthly snapshots:

1. **Create materialized views:**
   ```sql
   CREATE MATERIALIZED VIEW transfer_monthly_view AS
   SELECT
     date_trunc('month', transfer_date) as snapshot_date,
     reason,
     asset_category_id,
     source_location_id,
     destination_location_id,
     source_department_id,
     destination_department_id,
     status,
     COUNT(*) as transfer_count
   FROM
     asset_transfer_history
   GROUP BY
     date_trunc('month', transfer_date),
     reason,
     asset_category_id,
     source_location_id,
     destination_location_id,
     source_department_id,
     destination_department_id,
     status;
   ```

2. **Schedule regular refreshes:**
   - Set up a scheduled job to refresh the materialized view daily or weekly
   - This provides the performance benefits without introducing data redundancy

3. **Index the view:**
   ```sql
   CREATE INDEX idx_transfer_monthly_view_date ON transfer_monthly_view(snapshot_date);
   ```

This approach provides the performance benefits of pre-aggregated data without introducing a separate data structure that needs to be maintained and synchronized.