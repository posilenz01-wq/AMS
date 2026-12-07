# Asset Disposal Visualization Tasks

This document outlines the implementation tasks for the Asset Disposal Visualization features based on the user stories in [asset-disposal-visualization.md](../../user_stories/dashboard-reporting/asset-disposal-visualization.md).

## Backend Tasks

### API Endpoints

#### 1. Monthly Asset Disposal API

- **GET /api/v1/dashboard/charts/monthly-disposals**
  - **Purpose**: Retrieve monthly counts of disposed assets
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria (date range, asset category, disposal reason, department)
  - **Response Schema**:
    ```json
    {
      "chartType": "monthlyDisposals",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "data": [
        {
          "month": "2025-01",
          "count": 23
        },
        {
          "month": "2025-02",
          "count": 18
        }
        // Additional months...
      ]
    }
    ```

#### 2. Disposal Reason Analysis API

- **GET /api/v1/dashboard/charts/disposal-reasons**
  - **Purpose**: Retrieve breakdown of disposals by reason
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "disposalReasons",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "data": [
        {
          "reason": "End of Life",
          "count": 87,
          "percentage": 42.6
        },
        {
          "reason": "Damaged Beyond Repair",
          "count": 45,
          "percentage": 22.1
        },
        {
          "reason": "Obsolete Technology",
          "count": 38,
          "percentage": 18.6
        }
        // Additional reasons...
      ]
    }
    ```

#### 3. Financial Impact of Disposals API

- **GET /api/v1/dashboard/charts/disposal-financial-impact**
  - **Purpose**: Retrieve financial metrics for disposed assets
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
    - `groupBy` (query, optional): Grouping period ("month", "quarter", "year")
  - **Response Schema**:
    ```json
    {
      "chartType": "disposalFinancialImpact",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "groupBy": "month",
      "data": [
        {
          "period": "2025-01",
          "bookValue": 45000.00,
          "soldValue": 12500.00,
          "gainLoss": -32500.00
        },
        {
          "period": "2025-02",
          "bookValue": 38000.00,
          "soldValue": 9800.00,
          "gainLoss": -28200.00
        }
        // Additional periods...
      ],
      "totals": {
        "bookValue": 520000.00,
        "soldValue": 142000.00,
        "gainLoss": -378000.00
      }
    }
    ```

#### 4. Disposal by Asset Category API

- **GET /api/v1/dashboard/charts/disposal-by-category**
  - **Purpose**: Retrieve breakdown of disposals by asset category
  - **Request Parameters**:
    - `filters` (query, optional): JSON object with filter criteria
    - `period` (query, optional): Time period to analyze (default: last 12 months)
  - **Response Schema**:
    ```json
    {
      "chartType": "disposalByCategory",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "Last 12 months",
      "data": [
        {
          "category": "IT Equipment",
          "count": 95,
          "percentage": 46.6
        },
        {
          "category": "Office Furniture",
          "count": 42,
          "percentage": 20.6
        },
        {
          "category": "Vehicles",
          "count": 12,
          "percentage": 5.9
        }
        // Additional categories...
      ]
    }
    ```

#### 5. Disposal Trend Analysis API

- **GET /api/v1/dashboard/charts/disposal-trend**
  - **Purpose**: Retrieve disposal trends over time
  - **Request Parameters**:
    - `period` (query): Time period ("monthly", "quarterly", "yearly")
    - `timeRange` (query, optional): Number of periods to include (default: 12 for monthly, 8 for quarterly, 5 for yearly)
    - `filters` (query, optional): JSON object with filter criteria
  - **Response Schema**:
    ```json
    {
      "chartType": "disposalTrend",
      "lastUpdated": "2025-08-28T14:30:00Z",
      "period": "monthly",
      "data": [
        {
          "date": "2025-01",
          "count": 23,
          "previousYearCount": 18
        },
        {
          "date": "2025-02",
          "count": 18,
          "previousYearCount": 21
        }
        // Additional periods...
      ],
      "trendDirection": "decreasing",
      "yearOverYearChange": -8.5,
      "milestones": [
        {
          "date": "2025-03",
          "description": "New disposal policy implemented"
        }
      ]
    }
    ```

### Database Changes

#### 1. Disposal Financial Tracking Table

```sql
CREATE TABLE disposal_financial_tracking (
  id SERIAL PRIMARY KEY,
  disposal_id INTEGER NOT NULL REFERENCES asset_disposals(id),
  asset_id INTEGER NOT NULL REFERENCES assets(id),
  category_id INTEGER REFERENCES asset_categories(id),
  reason_id INTEGER REFERENCES disposal_reasons(id),
  department_id INTEGER REFERENCES departments(id),
  disposal_date DATE NOT NULL,
  book_value DECIMAL(12,2) NOT NULL,
  sold_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  gain_loss DECIMAL(12,2) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_disposal_financial_tracking_disposal_id ON disposal_financial_tracking(disposal_id);
CREATE INDEX idx_disposal_financial_tracking_disposal_date ON disposal_financial_tracking(disposal_date);
```

#### 2. Disposal Monthly Snapshot Table (for trend analysis)

```sql
CREATE TABLE disposal_monthly_snapshots (
  id SERIAL PRIMARY KEY,
  snapshot_date DATE NOT NULL,
  reason_id INTEGER REFERENCES disposal_reasons(id),
  category_id INTEGER REFERENCES asset_categories(id),
  department_id INTEGER REFERENCES departments(id),
  disposal_count INTEGER NOT NULL,
  book_value_total DECIMAL(14,2) NOT NULL,
  sold_value_total DECIMAL(14,2) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(snapshot_date, reason_id, category_id, department_id)
);

CREATE INDEX idx_disposal_monthly_snapshots_date ON disposal_monthly_snapshots(snapshot_date);
```

### Business Logic

#### 1. Monthly Disposal Count Query

```python
def get_monthly_disposal_count(filters=None, months=12):
    """Get monthly disposal counts for the last N months"""
    # Calculate date range
    end_date = datetime.now().date().replace(day=1)  # First day of current month
    start_date = (end_date - relativedelta(months=months-1)).replace(day=1)  # First day of start month
    
    # Base query
    query = """
        SELECT 
            TO_CHAR(disposal_date, 'YYYY-MM') as month,
            COUNT(DISTINCT disposal_id) as disposal_count
        FROM 
            disposal_financial_tracking
        WHERE 
            disposal_date >= %s AND
            disposal_date < %s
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
        
        if 'department_id' in filters:
            query += " AND department_id = %s"
            params.append(filters['department_id'])
    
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
        'chartType': 'monthlyDisposals',
        'lastUpdated': datetime.now().isoformat(),
        'data': complete_results
    }
```

#### 2. Disposal Financial Impact Calculation

```python
def get_disposal_financial_impact(filters=None, period='last_12_months', group_by='month'):
    """Get financial impact of disposals for the specified period"""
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
    
    # Determine date format based on grouping
    if group_by == 'month':
        date_format = 'YYYY-MM'
        date_trunc = 'month'
    elif group_by == 'quarter':
        date_format = 'YYYY-"Q"Q'
        date_trunc = 'quarter'
    elif group_by == 'year':
        date_format = 'YYYY'
        date_trunc = 'year'
    else:
        # Default to month
        date_format = 'YYYY-MM'
        date_trunc = 'month'
    
    # Base query
    query = f"""
        SELECT 
            TO_CHAR(DATE_TRUNC('{date_trunc}', disposal_date), '{date_format}') as period,
            SUM(book_value) as book_value,
            SUM(sold_value) as sold_value,
            SUM(gain_loss) as gain_loss
        FROM 
            disposal_financial_tracking
        WHERE 
            disposal_date >= %s AND
            disposal_date <= %s
    """
    
    params = [start_date, end_date]
    
    # Apply filters if provided
    if filters:
        # Similar filter logic as in get_monthly_disposal_count
        pass
    
    # Group by period and order
    query += f"""
        GROUP BY 
            DATE_TRUNC('{date_trunc}', disposal_date)
        ORDER BY 
            DATE_TRUNC('{date_trunc}', disposal_date)
    """
    
    # Execute query
    cursor = connection.cursor()
    cursor.execute(query, params)
    
    # Process results
    results = []
    for row in cursor.fetchall():
        period_str, book_value, sold_value, gain_loss = row
        results.append({
            'period': period_str,
            'bookValue': float(book_value),
            'soldValue': float(sold_value),
            'gainLoss': float(gain_loss)
        })
    
    # Calculate totals
    total_book_value = sum(item['bookValue'] for item in results)
    total_sold_value = sum(item['soldValue'] for item in results)
    total_gain_loss = sum(item['gainLoss'] for item in results)
    
    return {
        'chartType': 'disposalFinancialImpact',
        'lastUpdated': datetime.now().isoformat(),
        'period': period,
        'groupBy': group_by,
        'data': results,
        'totals': {
            'bookValue': total_book_value,
            'soldValue': total_sold_value,
            'gainLoss': total_gain_loss
        }
    }
```

#### 3. Year-over-Year Disposal Trend Analysis

```python
def get_disposal_trend_with_yoy(period='monthly', time_range=12, filters=None):
    """Get disposal trend with year-over-year comparison"""
    # Determine date format and interval based on period
    if period == 'monthly':
        date_format = 'YYYY-MM'
        interval = 'month'
    elif period == 'quarterly':
        date_format = 'YYYY-"Q"Q'
        interval = 'quarter'
    elif period == 'yearly':
        date_format = 'YYYY'
        interval = 'year'
    else:
        raise ValueError(f"Invalid period: {period}")
    
    # Calculate current period range
    end_date = datetime.now().date()
    
    if period == 'monthly':
        start_date = end_date - relativedelta(months=time_range-1)
    elif period == 'quarterly':
        start_date = end_date - relativedelta(months=(time_range-1)*3)
    else:  # yearly
        start_date = end_date - relativedelta(years=time_range-1)
    
    # Calculate previous year period range
    prev_end_date = end_date - relativedelta(years=1)
    prev_start_date = start_date - relativedelta(years=1)
    
    # Query for current period
    current_data = get_disposal_counts_by_period(start_date, end_date, date_format, filters)
    
    # Query for previous year period
    previous_data = get_disposal_counts_by_period(prev_start_date, prev_end_date, date_format, filters)
    
    # Combine the data
    result_data = []
    total_current = 0
    total_previous = 0
    
    for current_item in current_data:
        period_str = current_item['period']
        current_count = current_item['count']
        total_current += current_count
        
        # Find matching previous year period
        previous_count = 0
        for prev_item in previous_data:
            if get_comparable_period(prev_item['period']) == get_comparable_period(period_str):
                previous_count = prev_item['count']
                total_previous += previous_count
                break
        
        result_data.append({
            'date': period_str,
            'count': current_count,
            'previousYearCount': previous_count
        })
    
    # Calculate year-over-year change
    if total_previous > 0:
        yoy_change = ((total_current - total_previous) / total_previous) * 100
    else:
        yoy_change = 0
    
    # Determine trend direction
    if yoy_change > 5:
        trend_direction = "increasing"
    elif yoy_change < -5:
        trend_direction = "decreasing"
    else:
        trend_direction = "stable"
    
    # Get milestone data
    milestones = get_disposal_milestones(start_date, end_date)
    
    return {
        'chartType': 'disposalTrend',
        'lastUpdated': datetime.now().isoformat(),
        'period': period,
        'data': result_data,
        'trendDirection': trend_direction,
        'yearOverYearChange': round(yoy_change, 1),
        'milestones': milestones
    }
```

## Frontend Tasks

### UI Components

#### 1. Monthly Asset Disposal Chart Component

- Create a component to display monthly disposal counts as a bar chart
- Implement proper month formatting on the x-axis
- Add tooltips showing the exact count when hovering over bars
- Include a trend line option to visualize the overall direction
- Support zooming to focus on specific time periods

#### 2. Disposal Reason Analysis Component

- Create a component to display disposal reasons as a pie/donut chart
- Add tooltips showing reason name, count, and percentage when hovering over segments
- Include a legend with reason names, colors, and counts
- Support switching between pie chart and bar chart views
- Implement sorting options for bar chart view

#### 3. Financial Impact Chart Component

- Create a component to display financial impact as a waterfall or stacked bar chart
- Show book value, sold value, and gain/loss with appropriate color coding
- Add tooltips with detailed financial information when hovering over chart elements
- Include period selection (monthly, quarterly, yearly)
- Display totals and summary metrics prominently

#### 4. Disposal by Category Component

- Create a component to display disposal by category as a pie/donut chart
- Add tooltips showing category name, count, and percentage when hovering over segments
- Include a legend with category names, colors, and counts
- Support switching between pie chart and bar chart views
- Implement sorting options for bar chart view

#### 5. Disposal Trend Analysis Component

- Create a component to display disposal trends as a line chart
- Implement time period selection (monthly, quarterly, yearly)
- Add year-over-year comparison option with dual lines
- Include milestone markers on the timeline with tooltips
- Display trend direction and percentage change prominently

#### 6. Disposal Filter Component

- Create a reusable filter component for disposal visualizations
- Implement filter controls for date range, asset category, disposal reason, and department
- Add clear filters button and saved filter functionality
- Display active filter indicators
- Ensure filters apply to all disposal charts simultaneously

### API Calls

#### 1. Asset Disposal Visualization Service

```typescript
// disposal-visualization.service.ts
export class DisposalVisualizationService {
  constructor(private http: HttpClient) {}
  
  getMonthlyDisposals(filters?: DisposalFilters): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/monthly-disposals', { params });
  }
  
  getDisposalReasons(filters?: DisposalFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/disposal-reasons', { params });
  }
  
  getFinancialImpact(
    filters?: DisposalFilters,
    period?: string,
    groupBy?: string
  ): Observable<FinancialChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    if (groupBy) {
      params = params.set('groupBy', groupBy);
    }
    return this.http.get<FinancialChartData>('/api/v1/dashboard/charts/disposal-financial-impact', { params });
  }
  
  getDisposalByCategory(filters?: DisposalFilters, period?: string): Observable<ChartData> {
    let params = new HttpParams();
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    if (period) {
      params = params.set('period', period);
    }
    return this.http.get<ChartData>('/api/v1/dashboard/charts/disposal-by-category', { params });
  }
  
  getDisposalTrend(
    period: string,
    timeRange?: number,
    filters?: DisposalFilters
  ): Observable<TrendChartData> {
    let params = new HttpParams()
      .set('period', period);
    
    if (timeRange) {
      params = params.set('timeRange', timeRange.toString());
    }
    
    if (filters) {
      params = params.set('filters', JSON.stringify(filters));
    }
    
    return this.http.get<TrendChartData>('/api/v1/dashboard/charts/disposal-trend', { params });
  }
}
```

#### 2. Disposal Dashboard Component

```typescript
// disposal-dashboard.component.ts
export class DisposalDashboardComponent implements OnInit, OnDestroy {
  private refreshSubscription: Subscription;
  
  monthlyDisposals: ChartData;
  disposalReasons: ChartData;
  financialImpact: FinancialChartData;
  disposalByCategory: ChartData;
  disposalTrend: TrendChartData;
  
  filters: DisposalFilters = {};
  selectedPeriod = 'last_12_months';
  selectedGroupBy = 'month';
  selectedTrendPeriod = 'monthly';
  
  isLoading = {
    monthly: false,
    reasons: false,
    financial: false,
    category: false,
    trend: false
  };
  
  constructor(private disposalService: DisposalVisualizationService) {}
  
  ngOnInit() {
    this.loadAllCharts();
    this.setupAutoRefresh();
  }
  
  loadAllCharts() {
    this.loadMonthlyDisposals();
    this.loadDisposalReasons();
    this.loadFinancialImpact();
    this.loadDisposalByCategory();
    this.loadDisposalTrend();
  }
  
  loadMonthlyDisposals() {
    this.isLoading.monthly = true;
    this.disposalService.getMonthlyDisposals(this.filters).subscribe(
      data => {
        this.monthlyDisposals = data;
        this.isLoading.monthly = false;
      },
      error => {
        console.error('Failed to load monthly disposals', error);
        this.isLoading.monthly = false;
      }
    );
  }
  
  loadFinancialImpact() {
    this.isLoading.financial = true;
    this.disposalService.getFinancialImpact(
      this.filters, 
      this.selectedPeriod, 
      this.selectedGroupBy
    ).subscribe(
      data => {
        this.financialImpact = data;
        this.isLoading.financial = false;
      },
      error => {
        console.error('Failed to load financial impact', error);
        this.isLoading.financial = false;
      }
    );
  }
  
  // Similar methods for other chart types...
  
  applyFilters(filters: DisposalFilters) {
    this.filters = filters;
    this.loadAllCharts();
  }
  
  changePeriod(period: string) {
    this.selectedPeriod = period;
    this.loadDisposalReasons();
    this.loadFinancialImpact();
    this.loadDisposalByCategory();
  }
  
  changeGroupBy(groupBy: string) {
    this.selectedGroupBy = groupBy;
    this.loadFinancialImpact();
  }
  
  changeTrendPeriod(period: string) {
    this.selectedTrendPeriod = period;
    this.loadDisposalTrend();
  }
  
  formatCurrency(value: number): string {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(value);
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

#### 1. Viewing Monthly Disposal Trends

1. User navigates to the disposal dashboard
2. System displays loading indicators for each chart
3. System loads monthly disposal chart showing counts for the last 12 months
4. User can hover over bars to see exact disposal counts for each month
5. User can see the overall trend direction
6. User can filter the data by category, reason, or department

#### 2. Analyzing Disposal Reasons

1. User views the disposal reason analysis chart
2. System displays a pie chart showing the breakdown of disposals by reason
3. User can hover over segments to see detailed counts and percentages
4. User can switch to bar chart view for easier comparison
5. User can sort reasons by count or alphabetically
6. User can filter by date range to see how reasons change over time

#### 3. Assessing Financial Impact

1. User navigates to the financial impact section
2. System loads financial data grouped by the selected period (month, quarter, year)
3. User can see book value, sold value, and gain/loss for each period
4. User can hover over chart elements to see detailed financial information
5. User can view totals and summary metrics for the entire period
6. User can change the grouping period to analyze at different levels of detail

#### 4. Comparing Year-over-Year Trends

1. User views the disposal trend analysis chart
2. System loads trend data with current and previous year comparison
3. User can see the percentage change year-over-year
4. User can select different time periods (monthly, quarterly, yearly)
5. User can hover over data points to see detailed comparison information
6. User can view milestone markers indicating significant events

## Dependencies & Assumptions

### Prerequisites

- Asset disposal system with reason, category, and financial data
- Historical disposal data for trend analysis
- User permission system to verify "View Asset Disposal history" permission

### Cross-Team Needs

- UX team should provide mockups for disposal visualization charts
- Backend team needs to implement financial tracking for disposals
- Finance team needs to provide requirements for financial impact calculations
- Data team needs to ensure disposal history is properly maintained