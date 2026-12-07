# Activity Metrics Visualization Tasks

This document outlines the implementation tasks for the Activity Metrics Visualization features based on the user stories in [activity-metrics-visualization.md](../../user_stories/dashboard-reporting/activity-metrics-visualization.md).

## Backend Tasks

### API Endpoints

#### 1. Activities SLA Adherence API

- **GET /api/v1/dashboard/charts/activity-sla**
  - **Purpose**: Retrieve monthly counts of activities completed within and outside SLA
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria (date range, activity type, priority, department)
  - **Response Schema**:
    ```json
    {
      "chartType": "activitySLA",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        {
          "month": "2025-01",
          "withinSLA": 245,
          "outsideSLA": 32,
          "adherenceRate": 88.4
        },
        {
          "month": "2025-02",
          "withinSLA": 263,
          "outsideSLA": 28,
          "adherenceRate": 90.4
        }
        // Additional months...
      ]
    }
    ```

#### 2. Activity Type SLA Breakdown API

- **GET /api/v1/dashboard/charts/activity-type-sla**
  - **Purpose**: Retrieve SLA adherence percentages for each activity type
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 3 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "activityTypeSLA",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 3 months",
      "data": [
        {
          "activityType": "Maintenance",
          "withinSLA": 187,
          "outsideSLA": 14,
          "adherenceRate": 93.0,
          "target": 95.0
        },
        {
          "activityType": "Inspection",
          "withinSLA": 142,
          "outsideSLA": 8,
          "adherenceRate": 94.7,
          "target": 90.0
        }
        // Additional activity types...
      ]
    }
    ```

#### 3. SLA Trend Analysis API

- **GET /api/v1/dashboard/charts/sla-trend**
  - **Purpose**: Retrieve SLA adherence trends over time
  - **Request Parameters**:
    - `period` (query): Time period ("monthly", "quarterly", "yearly")
    - `timeRange` (query, optional): Number of periods to include (default: 12 for monthly, 8 for quarterly, 5 for yearly)
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "slaTrend",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "monthly",
      "data": [
        {
          "date": "2025-01",
          "adherenceRate": 88.4,
          "target": 90.0
        },
        {
          "date": "2025-02",
          "adherenceRate": 90.4,
          "target": 90.0
        }
        // Additional periods...
      ],
      "forecast": [
        {
          "date": "2025-09",
          "adherenceRate": 92.8,
          "target": 90.0,
          "isProjection": true
        },
        {
          "date": "2025-10",
          "adherenceRate": 93.2,
          "target": 90.0,
          "isProjection": true
        }
      ],
      "milestones": [
        {
          "date": "2025-03",
          "description": "New SLA policy implemented"
        }
      ],
      "trendDirection": "improving"
    }
    ```

#### 4. SLA Performance by Department API

- **GET /api/v1/dashboard/charts/department-sla**
  - **Purpose**: Retrieve SLA adherence percentages for each department
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 3 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "departmentSLA",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 3 months",
      "data": [
        {
          "department": "IT",
          "withinSLA": 98,
          "outsideSLA": 4,
          "adherenceRate": 96.1,
          "target": 95.0
        },
        {
          "department": "Facilities",
          "withinSLA": 112,
          "outsideSLA": 18,
          "adherenceRate": 86.2,
          "target": 90.0
        }
        // Additional departments...
      ]
    }
    ```

#### 5. SLA Threshold Configuration API

- **GET /api/v1/dashboard/config/sla-thresholds**
  - **Purpose**: Retrieve SLA threshold configuration
  - **Request Parameters**: None
  - **Response Schema**:
    ```json
    {
      "thresholds": [
        {
          "level": "excellent",
          "minValue": 95.0,
          "color": "#4CAF50"
        },
        {
          "level": "good",
          "minValue": 90.0,
          "color": "#8BC34A"
        },
        {
          "level": "fair",
          "minValue": 80.0,
          "color": "#FFC107"
        },
        {
          "level": "poor",
          "minValue": 0.0,
          "color": "#F44336"
        }
      ],
      "defaultTarget": 90.0
    }
    ```

- **PUT /api/v1/dashboard/config/sla-thresholds** (Admin only)
  - **Purpose**: Update SLA threshold configuration
  - **Request Body**: Same as GET response schema
  - **Response**: Updated configuration

### Database Changes

#### 1. Activity SLA Tracking Table

```sql
CREATE TABLE activity_sla_tracking (
  id SERIAL PRIMARY KEY,
  activity_id INTEGER NOT NULL REFERENCES activities(id),
  activity_type_id INTEGER NOT NULL REFERENCES activity_types(id),
  department_id INTEGER REFERENCES departments(id),
  priority_id INTEGER REFERENCES priorities(id),
  start_date TIMESTAMP NOT NULL,
  due_date TIMESTAMP NOT NULL,
  completion_date TIMESTAMP,
  is_within_sla BOOLEAN,
  sla_target_hours INTEGER NOT NULL,
  actual_hours INTEGER,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_activity_sla_tracking_activity_id ON activity_sla_tracking(activity_id);
CREATE INDEX idx_activity_sla_tracking_start_date ON activity_sla_tracking(start_date);
CREATE INDEX idx_activity_sla_tracking_completion_date ON activity_sla_tracking(completion_date);
```

#### 2. SLA Threshold Configuration Table

```sql
CREATE TABLE sla_threshold_config (
  id SERIAL PRIMARY KEY,
  level VARCHAR(50) NOT NULL,
  min_value DECIMAL(5,2) NOT NULL,
  color VARCHAR(20) NOT NULL,
  display_order INTEGER NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(level)
);

CREATE TABLE sla_targets (
  id SERIAL PRIMARY KEY,
  entity_type VARCHAR(50) NOT NULL, -- 'global', 'activity_type', 'department'
  entity_id INTEGER, -- NULL for global
  target_value DECIMAL(5,2) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(entity_type, entity_id)
);
```

### Business Logic

#### 1. SLA Adherence Calculation

```python
def calculate_sla_adherence(activity):
    """Calculate if an activity was completed within SLA"""
    if not activity.completion_date:
        return None  # Activity not completed yet
    
    # Get SLA target hours based on activity type and priority
    sla_target = get_sla_target_hours(activity.activity_type_id, activity.priority_id)
    
    # Calculate actual hours (excluding non-working hours if applicable)
    start_date = activity.start_date
    completion_date = activity.completion_date
    actual_hours = calculate_working_hours(start_date, completion_date)
    
    # Determine if within SLA
    is_within_sla = actual_hours <= sla_target
    
    # Record SLA tracking data
    tracking = ActivitySLATracking(
        activity_id=activity.id,
        activity_type_id=activity.activity_type_id,
        department_id=activity.department_id,
        priority_id=activity.priority_id,
        start_date=start_date,
        due_date=activity.due_date,
        completion_date=completion_date,
        is_within_sla=is_within_sla,
        sla_target_hours=sla_target,
        actual_hours=actual_hours
    )
    tracking.save()
    
    return is_within_sla
```

#### 2. Monthly SLA Adherence Query

```python
def get_monthly_sla_adherence(filters=None, months=12):
    """Get monthly SLA adherence data for the last N months"""
    # Calculate date range
    end_date = datetime.now().date().replace(day=1)  # First day of current month
    start_date = (end_date - relativedelta(months=months-1)).replace(day=1)  # First day of start month
    
    # Base query
    query = """
        SELECT 
            TO_CHAR(completion_date, 'YYYY-MM') as month,
            COUNT(*) FILTER (WHERE is_within_sla = TRUE) as within_sla,
            COUNT(*) FILTER (WHERE is_within_sla = FALSE) as outside_sla,
            ROUND(
                (COUNT(*) FILTER (WHERE is_within_sla = TRUE)::DECIMAL / 
                NULLIF(COUNT(*), 0)) * 100, 
                1
            ) as adherence_rate
        FROM 
            activity_sla_tracking
        WHERE 
            completion_date >= %s AND
            completion_date < %s
    """
    
    params = [start_date, end_date + relativedelta(months=1)]
    
    # Apply filters if provided
    if filters:
        if 'activity_type_id' in filters:
            query += " AND activity_type_id = %s"
            params.append(filters['activity_type_id'])
        
        if 'department_id' in filters:
            query += " AND department_id = %s"
            params.append(filters['department_id'])
        
        if 'priority_id' in filters:
            query += " AND priority_id = %s"
            params.append(filters['priority_id'])
    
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
        month, within_sla, outside_sla, adherence_rate = row
        results.append({
            'month': month,
            'withinSLA': within_sla,
            'outsideSLA': outside_sla,
            'adherenceRate': adherence_rate or 0.0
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
                'withinSLA': 0,
                'outsideSLA': 0,
                'adherenceRate': 0.0
            })
    
    return {
        'chartType': 'activitySLA',
        'lastUpdated': datetime.now().isoformat(),
        'data': complete_results
    }
```

#### 3. SLA Forecast Calculation

```python
def calculate_sla_forecast(historical_data, periods=3):
    """Calculate SLA adherence forecast based on historical data"""
    # Extract historical adherence rates
    rates = [item['adherenceRate'] for item in historical_data]
    
    # Need at least 3 data points for forecasting
    if len(rates) < 3:
        return []
    
    # Simple moving average forecast
    # In a real implementation, use more sophisticated time series forecasting
    last_3_avg = sum(rates[-3:]) / 3
    last_6_avg = sum(rates[-6:]) / 6 if len(rates) >= 6 else last_3_avg
    
    # Calculate trend
    trend = last_3_avg - last_6_avg
    
    # Generate forecast
    forecast = []
    last_date = datetime.strptime(historical_data[-1]['month'], '%Y-%m')
    last_rate = rates[-1]
    
    for i in range(1, periods + 1):
        forecast_date = last_date + relativedelta(months=i)
        forecast_rate = last_rate + (trend * i)
        
        # Cap the forecast rate between 0 and 100
        forecast_rate = max(0, min(100, forecast_rate))
        
        forecast.append({
            'date': forecast_date.strftime('%Y-%m'),
            'adherenceRate': round(forecast_rate, 1),
            'target': 90.0,  # Get from configuration
            'isProjection': True
        })
    
    return forecast
```

## Frontend Tasks

### UI Components

#### 1. Activities SLA Adherence Chart Component

- Create a component to display monthly SLA adherence as a stacked bar chart
- Show within-SLA and outside-SLA counts in different colors
- Add a line overlay showing the adherence percentage
- Include tooltips with detailed information when hovering over bars
- Support zooming to focus on specific time periods

#### 2. Activity Type SLA Breakdown Component

- Create a component to display SLA adherence by activity type as a horizontal bar chart
- Show adherence percentage with color coding based on threshold levels
- Add target markers to indicate SLA targets for each activity type
- Include tooltips with detailed counts when hovering over bars
- Implement sorting options (alphabetical, adherence rate)

#### 3. SLA Trend Analysis Component

- Create a component to display SLA adherence trends as a line chart
- Implement time period selection (monthly, quarterly, yearly)
- Add target line to show SLA target threshold
- Include forecast projection with distinct styling
- Add milestone markers on the timeline with tooltips
- Support toggling between percentage view and count view

#### 4. Department SLA Performance Component

- Create a component to display SLA adherence by department as a horizontal bar chart
- Show adherence percentage with color coding based on threshold levels
- Add target markers to indicate SLA targets for each department
- Include tooltips with detailed counts when hovering over bars
- Implement sorting options (alphabetical, adherence rate)

#### 5. SLA Threshold Indicator Component

- Create a reusable component for displaying SLA performance levels
- Implement color coding based on configured thresholds
- Support different display modes (icon, text, progress bar)
- Add tooltips explaining the threshold levels
- Include animation for threshold transitions

#### 6. SLA Filter Component

- Create a reusable filter component for SLA visualizations
- Implement filter controls for date range, activity type, priority, and department
- Add clear filters button and saved filter functionality
- Display active filter indicators
- Ensure filters apply to all SLA charts simultaneously

### API Calls

#### 1. Activity Metrics Service

```typescript
// activity-metrics.service.ts
export class ActivityMetricsService {
  constructor(private http: HttpClient) {}
  
  getActivitySLAAdherence(filters?: ActivityFilters): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/activity-sla', { params });
  }
  
  getActivityTypeSLABreakdown(filters?: ActivityFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/activity-type-sla', { params });
  }
  
  getSLATrend(period: string, timeRange?: number, filters?: ActivityFilters): Observable<TrendChartData> {
    let params = new HttpParams()
      .set('period', period);
    
    if (timeRange) {
      params = params.set('timeRange', timeRange.toString());
    }
    
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    
    return this.http.get<TrendChartData>('/api/v1/dashboard/charts/sla-trend', { params });
  }
  
  getDepartmentSLAPerformance(filters?: ActivityFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/department-sla', { params });
  }
  
  getSLAThresholds(): Observable<ThresholdConfig> {
    return this.http.get<ThresholdConfig>('/api/v1/dashboard/config/sla-thresholds');
  }
  
  updateSLAThresholds(config: ThresholdConfig): Observable<ThresholdConfig> {
    return this.http.put<ThresholdConfig>('/api/v1/dashboard/config/sla-thresholds', config);
  }
}
```

#### 2. Activity Metrics Dashboard Component

```typescript
// activity-metrics-dashboard.component.ts
export class ActivityMetricsDashboardComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  
  slaAdherence: ChartData;
  activityTypeSLA: ChartData;
  slaTrend: TrendChartData;
  departmentSLA: ChartData;
  thresholds: ThresholdConfig;
  
  filters: ActivityFilters = {};
  selectedPeriod = 'monthly';
  isLoading = {
    adherence: false,
    activityType: false,
    trend: false,
    department: false,
    thresholds: false
  };
  
  constructor(private activityMetricsService: ActivityMetricsService) {}
  
  ngOnInit() {
    this.loadThresholds();
    this.loadAllCharts();
    this.setupAutoRefresh();
  }
  
  loadAllCharts() {
    this.loadSLAAdherence();
    this.loadActivityTypeSLA();
    this.loadSLATrend(this.selectedPeriod);
    this.loadDepartmentSLA();
  }
  
  loadSLAAdherence() {
    this.isLoading.adherence = true;
    this.activityMetricsService.getActivitySLAAdherence(this.filters).subscribe(
      data => {
        this.slaAdherence = data;
        this.isLoading.adherence = false;
      },
      error => {
        console.error('Failed to load SLA adherence', error);
        this.isLoading.adherence = false;
      }
    );
  }
  
  loadThresholds() {
    this.isLoading.thresholds = true;
    this.activityMetricsService.getSLAThresholds().subscribe(
      data => {
        this.thresholds = data;
        this.isLoading.thresholds = false;
      },
      error => {
        console.error('Failed to load SLA thresholds', error);
        this.isLoading.thresholds = false;
      }
    );
  }
  
  // Similar methods for other chart types...
  
  applyFilters(filters: ActivityFilters) {
    this.filters = filters;
    this.loadAllCharts();
  }
  
  changePeriod(period: string) {
    this.selectedPeriod = period;
    this.loadSLATrend(period);
  }
  
  getThresholdColor(value: number): string {
    if (!this.thresholds) {
      return '#9E9E9E'; // Default gray
    }
    
    // Find the appropriate threshold level
    for (const threshold of this.thresholds.thresholds) {
      if (value >= threshold.minValue) {
        return threshold.color;
      }
    }
    
    return this.thresholds.thresholds[this.thresholds.thresholds.length - 1].color;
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

#### 1. Viewing SLA Adherence Overview

1. User navigates to the activity metrics dashboard
2. System displays loading indicators for each chart
3. System loads monthly SLA adherence chart showing within-SLA and outside-SLA counts
4. User can hover over bars to see detailed information for each month
5. User can see the adherence percentage trend line overlaid on the bars
6. System applies color coding based on configured thresholds

#### 2. Analyzing Activity Type Performance

1. User views the activity type SLA breakdown chart
2. System displays horizontal bars for each activity type with adherence percentages
3. User can sort activity types by name or adherence rate
4. User can hover over bars to see detailed counts and target values
5. System highlights activity types that are below their target thresholds
6. User can click on an activity type to filter other charts to that type

#### 3. Forecasting Future Performance

1. User navigates to the SLA trend analysis section
2. System loads default monthly trend data with historical adherence rates
3. System displays forecast projections for future periods
4. User can select different time periods (monthly, quarterly, yearly)
5. System updates trend chart with selected period data and new forecasts
6. User can hover over data points to see detailed information
7. User can view milestone markers indicating significant events

#### 4. Identifying Department Performance Issues

1. User views the department SLA performance chart
2. System displays horizontal bars for each department with adherence percentages
3. User can sort departments by name or adherence rate
4. System highlights departments that are below their target thresholds
5. User can hover over bars to see detailed counts and target values
6. User can click on a department to filter other charts to that department

## Dependencies & Assumptions

### Prerequisites

- Activity management system with SLA tracking capabilities
- Historical activity data for trend analysis and forecasting
- User permission system to verify "View Activities" permission

### Cross-Team Needs

- UX team should provide mockups for SLA visualization charts and threshold indicators
- Backend team needs to implement SLA calculation logic and tracking
- Data team needs to ensure activity completion times are accurately recorded
- Business stakeholders need to define SLA targets and threshold levels