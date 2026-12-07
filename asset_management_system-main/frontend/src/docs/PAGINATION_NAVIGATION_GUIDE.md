# Pagination Navigation Guide

This guide explains how to implement consistent pagination navigation across all listing screens in the application, ensuring users return to the correct page after performing actions like view, edit, add, or delete.

## Overview

The solution uses a performance-optimized approach with two main hooks:
- `usePaginationNavigation` - For listing pages (manages URL-based state with filtering)
- `useReturnToPaginatedList` - For detail/edit/create pages (handles return navigation)

## Key Features

- **Performance Optimized**: URL-based state management with minimal re-renders
- **Complete Filter Support**: Text filters, date ranges, sorting, and pagination
- **Browser Compatible**: Supports browser back/forward buttons and page refresh
- **Shareable URLs**: Complete state (pagination + filters) preserved in URL
- **Automatic State Persistence**: No manual state management required
- **Atomic Updates**: Prevents race conditions in filter updates

## Implementation

### 1. Listing Page Implementation

```tsx
// Example: AssetConditionsList.tsx
import { usePaginationNavigation } from '@/hooks/usePaginationNavigation';

const AssetConditionsList: React.FC = () => {
  const {
    pagination,
    handlePageChange,
    handleRowsPerPageChange,
    handleSortChange,
    handleFilterChange,
    clearFilters,
    getApiParams,
    hasActiveFilters,
    navigateToDetail,
    navigateToEdit,
    navigateToCreate,
    updateParams, // For atomic updates (e.g., date ranges)
  } = usePaginationNavigation();

  // Extract values for easier use
  const { page, rowsPerPage, sortKey, sortDirection, name, description, created_at_after, created_at_before } = pagination;
  
  // Load data when any state changes
  useEffect(() => {
    loadItems();
  }, [page, rowsPerPage, sortKey, sortDirection, name, description, created_at_after, created_at_before]);

  // Build API parameters (all filters included automatically)
  const buildQueryParams = () => {
    const apiParams = getApiParams();
    const { page_size, ...rest } = apiParams;
    return {
      ...rest,
      limit: page_size, // Backend expects 'limit', not 'page_size'
    };
  };

  // Navigation handlers (automatically save complete state)
  const handleViewItem = (id: string | number) => navigateToDetail(id, '/asset-conditions');
  const handleEditItem = (id: string | number) => navigateToEdit(id, '/asset-conditions');
  const handleCreateItem = () => navigateToCreate('/asset-conditions');

  // Single filter handlers
  const handleColumnFilterChange = (key: string, value: string) => {
    handleFilterChange(key, value);
  };

  // Date range filter handler (atomic update)
  const handleDateFilterChange = (
    afterKey: string,
    beforeKey: string,
    [startDate, endDate]: [string, string]
  ) => {
    // Update both dates simultaneously to prevent race conditions
    const updates: Record<string, string> = {};
    updates[afterKey] = startDate || '';
    updates[beforeKey] = endDate || '';
    updateParams(updates);
  };

  // ... rest of component
};
```

### 2. Detail Page Implementation

```tsx
// Example: AssetConditionDetail.tsx
import { useReturnToPaginatedList } from '@/hooks/useReturnToPaginatedList';

const AssetConditionDetail: React.FC = () => {
  const { returnToList, forwardReturnNavigation } = useReturnToPaginatedList('/asset-conditions');

  const handleBack = () => {
    returnToList('/asset-conditions'); // Restores complete state (page + filters)
  };

  const handleEdit = () => {
    // Forward navigation context to edit page
    forwardReturnNavigation(`/asset-conditions/${id}/edit`);
  };

  // ... rest of component
};
```

### 3. Form Page Implementation (Edit/Create)

```tsx
// Example: AssetConditionForm.tsx
import { useReturnToPaginatedList } from '@/hooks/useReturnToPaginatedList';

const AssetConditionForm: React.FC = () => {
  const { returnToList } = useReturnToPaginatedList('/asset-conditions');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      // ... save logic
      
      // Return to listing with complete restored state
      returnToList('/asset-conditions');
    } catch (error) {
      // Handle error
    }
  };

  const handleCancel = () => {
    returnToList('/asset-conditions'); // Restores exact previous state
  };

  // ... rest of component
};
```

## Advanced Features

### 1. Atomic Filter Updates

For complex filters like date ranges, use `updateParams` for atomic updates:

```tsx
const { updateParams } = usePaginationNavigation();

// Update multiple filters simultaneously
const handleComplexFilter = (filters: Record<string, string>) => {
  updateParams(filters); // All updates happen atomically
};

// Date range example
const handleDateRange = (startDate: string, endDate: string) => {
  updateParams({
    created_at_after: startDate,
    created_at_before: endDate,
  });
};
```

### 2. Complete State Management

The hook automatically manages:
- **Pagination**: `page`, `rowsPerPage`
- **Sorting**: `sortKey`, `sortDirection`
- **Text Filters**: `name`, `description`, `search`
- **Date Filters**: `created_at_after`, `created_at_before`
- **Custom Filters**: Any additional filter parameters

### 3. API Integration

```tsx
const { getApiParams } = usePaginationNavigation();

const loadData = async () => {
  const params = getApiParams();
  // params automatically includes:
  // { page: 2, page_size: 10, name: "test", created_at_after: "2024-01-01", ... }
  
  const data = await apiService.getData(params);
  setItems(data.results);
};
```

## Migration Guide

### For Existing Listing Components

1. **Replace existing pagination hooks**:
   ```tsx
   // Before
   const { page, setPage, filters, setFilters } = useCustomPagination();
   
   // After
   const { pagination, handlePageChange, handleFilterChange, updateParams } = usePaginationNavigation();
   ```

2. **Update filter handling**:
   ```tsx
   // Before - Manual filter management
   const handleFilterChange = (key, value) => {
     setFilters(prev => ({ ...prev, [key]: value }));
     setPage(0);
   };
   
   // After - Automatic filter management
   const handleFilterChange = (key, value) => {
     handleFilterChange(key, value); // Automatically resets page and updates URL
   };
   
   // For date ranges - use atomic updates
   const handleDateFilter = (startDate, endDate) => {
     updateParams({
       created_at_after: startDate,
       created_at_before: endDate,
     });
   };
   ```

3. **Update useEffect dependencies**:
   ```tsx
   // Before - Object dependencies (causes infinite loops)
   useEffect(() => {
     loadData();
   }, [page, rowsPerPage, filters]); // ❌ filters object recreated every render
   
   // After - Primitive dependencies (stable)
   const { page, rowsPerPage, name, description, created_at_after, created_at_before } = pagination;
   useEffect(() => {
     loadData();
   }, [page, rowsPerPage, name, description, created_at_after, created_at_before]); // ✅ Stable primitives
   ```

## Performance Optimizations

### 1. Prevent Infinite Re-renders
```tsx
// ❌ Wrong - causes infinite loops
const columnFilters = {
  name: pagination.name,
  description: pagination.description,
};
useEffect(() => loadData(), [columnFilters]); // Object recreated every render

// ✅ Correct - stable dependencies
const { name, description } = pagination;
useEffect(() => loadData(), [name, description]); // Primitive values are stable
```

### 2. Atomic Updates for Related Filters
```tsx
// ❌ Wrong - race conditions
handleFilterChange('created_at_after', startDate);
handleFilterChange('created_at_before', endDate); // May overwrite first call

// ✅ Correct - atomic update
updateParams({
  created_at_after: startDate,
  created_at_before: endDate,
}); // Both updated simultaneously
```

### 3. Efficient API Calls
```tsx
// The hook automatically includes all active filters
const buildQueryParams = () => {
  const apiParams = getApiParams();
  // apiParams contains: page, page_size, ordering, name, description, created_at_after, created_at_before
  
  // Custom backend mappings if needed
  const { page_size, ...rest } = apiParams;
  return {
    ...rest,
    limit: page_size, // Backend expects 'limit'
  };
};
```

## Common Patterns

### 1. Table Header Configuration
```tsx
const headerDetails: TableHeader<Item>[] = [
  {
    key: 'name',
    label: 'Name',
    type: 'text',
    sortable: true,
    sortKey: 'name',
    filterValue: name || '',
    onFilterChange: (value) => handleFilterChange('name', value as string),
    render: (item) => item.name,
  },
  {
    key: 'created_at',
    label: 'Created At',
    type: 'datePicker',
    sortable: true,
    sortKey: 'created_at',
    filterValue: [created_at_after || '', created_at_before || ''],
    onFilterChange: (value) => handleDateFilterChange(
      'created_at_after',
      'created_at_before',
      value as [string, string]
    ),
    render: (item) => new Date(item.created_at).toLocaleDateString(),
  },
];
```

### 2. Clear Filters Implementation
```tsx
const { clearFilters, hasActiveFilters } = usePaginationNavigation();

<Button
  onClick={clearFilters}
  disabled={!hasActiveFilters}
  startIcon={<FilterListIcon />}
>
  Clear Filters
</Button>
```

## Troubleshooting

### Common Issues

1. **Infinite API Calls**
   - **Cause**: Object dependencies in useEffect
   - **Solution**: Use primitive values from pagination object

2. **Date Filter Not Working**
   - **Cause**: Race conditions from sequential filter updates
   - **Solution**: Use `updateParams` for atomic updates

3. **Filters Not Persisting**
   - **Cause**: Missing filter parameters in `getApiParams`
   - **Solution**: Ensure all filters are included in API params

4. **State Not Restoring**
   - **Cause**: Mismatched listing paths between components
   - **Solution**: Use consistent base paths across related components

## Best Practices

1. **Use Atomic Updates**: For related filters (like date ranges), use `updateParams`
2. **Stable Dependencies**: Extract primitive values for useEffect dependencies
3. **Consistent Paths**: Use the same base path across all related components
4. **Error Handling**: Always handle navigation and API errors gracefully
5. **Performance**: Avoid recreating objects in render functions

## Complete Example

```tsx
// CompleteListingExample.tsx
import React, { useEffect, useState } from 'react';
import { usePaginationNavigation } from '@/hooks/usePaginationNavigation';

const LIST_PATH = '/items';

const CompleteListingExample: React.FC = () => {
  const {
    pagination,
    handlePageChange,
    handleRowsPerPageChange,
    handleSortChange,
    handleFilterChange,
    clearFilters,
    getApiParams,
    hasActiveFilters,
    navigateToDetail,
    navigateToEdit,
    navigateToCreate,
    updateParams,
  } = usePaginationNavigation();

  // Extract primitive values for stable dependencies
  const { page, rowsPerPage, sortKey, sortDirection, name, description, created_at_after, created_at_before } = pagination;

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  // Load data when any filter/pagination changes
  useEffect(() => {
    loadItems();
  }, [page, rowsPerPage, sortKey, sortDirection, name, description, created_at_after, created_at_before]);

  const loadItems = async () => {
    try {
      setLoading(true);
      const params = getApiParams(); // Includes all active filters
      const data = await itemService.getItems(params);
      setItems(data.results);
    } catch (error) {
      console.error('Failed to load items:', error);
    } finally {
      setLoading(false);
    }
  };

  // Navigation handlers
  const handleView = (id: string | number) => navigateToDetail(id, LIST_PATH);
  const handleEdit = (id: string | number) => navigateToEdit(id, LIST_PATH);
  const handleCreate = () => navigateToCreate(LIST_PATH);

  // Filter handlers
  const handleColumnFilter = (key: string, value: string) => {
    handleFilterChange(key, value);
  };

  const handleDateFilter = (afterKey: string, beforeKey: string, [start, end]: [string, string]) => {
    updateParams({ [afterKey]: start, [beforeKey]: end });
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Items</h3>
      {/* Your table/grid component with all filters working */}
    </div>
  );
};

export default CompleteListingExample;
```

This unified approach ensures consistent navigation behavior and complete filter functionality across all listing screens while maintaining optimal performance.