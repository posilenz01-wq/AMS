# Complete Auto Pagination Navigation Implementation Guide

This document provides step-by-step instructions for implementing complete auto pagination navigation across all listing pages in the Asset Management System (AMS).

## Overview

The complete auto pagination navigation feature ensures users return to the correct listing page with **ALL state preserved** after performing actions like add, edit, view, or delete. This includes:
- **Page number** (e.g., Page 4 → view → back → Page 4)
- **Rows per page** (e.g., 5 rows per page → edit → cancel → still 5 rows per page)
- **Search terms** and **filters** (all preserved)
- **Sort order** and **sort direction** (preserved)

## Key Benefits

- **Complete State Preservation**: Page, rowsPerPage, search, filters, and sort all preserved
- **URL-Based State Management**: Browser back/forward buttons work correctly
- **Minimal Code Changes**: Replace existing pagination state with single hook
- **Performance Optimized**: Lightweight utility with minimal overhead
- **Universal Application**: Works across all listing pages with the same pattern
- **Debounced Column Filters**: Prevents API calls on every keystroke

## Complete Implementation Steps

### Step 1: Import the Complete Pagination Hook

For listing components, replace all pagination state management:

```tsx
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useDebounce } from '@/hooks/useDebounce';
```

### Step 2: Replace All Pagination State Management

Replace your existing pagination state with the complete solution:

```tsx
// Before (Manual pagination state management)
const navigate = useNavigate();
const [page, setPage] = useState(0);
const [rowsPerPage, setRowsPerPage] = useState(10);
const [searchTerm, setSearchTerm] = useState('');
const [sortKey, setSortKey] = useState<string | null>(null);
const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc');
const [filters, setFilters] = useState({});

// After (Complete pagination navigation)
const navigate = useNavigate();
const pagination = useCompletePaginationNavigation(navigate, '/asset-categories');
const {
  page,
  rowsPerPage,
  searchTerm,
  sortKey,
  sortDirection,
  filters,
  handlePageChange,
  handleRowsPerPageChange,
  handleSearchChange,
  handleSortChange,
  handleFilterChange,
  clearFilters,
  getApiParams,
  toDetail,
  toEdit,
  toCreate,
  toListing,
  backToListing
} = pagination;
```

### Step 3: Implement Debounced Column Filters

Add local state for column filters to prevent API calls on every keystroke:

```tsx
// Local state for column filters (for immediate UI updates and debouncing)
const [localColumnSearch, setLocalColumnSearch] = useState({
  name: filters.name || '',
  parent_category: filters.parent_category || '',
});

const debouncedColumnSearchName = useDebounce(localColumnSearch.name, 500);
const debouncedColumnSearchParentCategory = useDebounce(localColumnSearch.parent_category, 500);

// Update URL parameters when debounced values change
useEffect(() => {
  if (debouncedColumnSearchName !== (filters.name || '')) {
    handleFilterChange('name', debouncedColumnSearchName);
  }
}, [debouncedColumnSearchName, filters.name, handleFilterChange]);

useEffect(() => {
  if (debouncedColumnSearchParentCategory !== (filters.parent_category || '')) {
    handleFilterChange('parent_category', debouncedColumnSearchParentCategory);
  }
}, [debouncedColumnSearchParentCategory, filters.parent_category, handleFilterChange]);

// Column filter change handler
const handleColumnFilterChange = (key: string, value: string) => {
  // Update local state immediately for UI responsiveness
  setLocalColumnSearch(prev => ({ ...prev, [key]: value }));
  // The debounced effect will update the URL parameters
};

// Clear filters handler
const handleClearFilters = () => {
  // Clear both URL filters and local state
  clearFilters();
  setLocalColumnSearch({
    name: '',
    parent_category: '',
  });
};
```

### Step 4: Update API Calls

Replace your manual API parameter building with the provided helper:

```tsx
const loadData = useCallback(async () => {
  try {
    setLoading(true);
    const apiParams = getApiParams();
    
    // Add component-specific filter mappings
    if (debouncedColumnSearchName) {
      apiParams.name = debouncedColumnSearchName;
    }
    if (debouncedColumnSearchParentCategory) {
      apiParams.parent_category__name = debouncedColumnSearchParentCategory;
    }
    
    const data = await service.getData(apiParams, sortOrder);
    setData(data.results);
    setTotalCount(data.count);
  } catch (error) {
    setError('Failed to load data');
  } finally {
    setLoading(false);
  }
}, [getApiParams, debouncedColumnSearchName, debouncedColumnSearchParentCategory, sortKey, sortDirection]);

useEffect(() => {
  loadData();
}, [loadData]);
```

### Step 5: Update Navigation Functions

Replace navigation calls with the auto pagination methods:

```tsx
// Before
const handleView = (id: string | number) => {
  navigate(`/your-path/${id}`);
};

// After
const handleView = (id: string | number) => {
  toDetail(String(id));
};
```

## Complete Example Implementation: Asset Categories

### After (Complete Auto Pagination)
```tsx
import { useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useDebounce } from '@/hooks/useDebounce';

const AssetCategoryList: React.FC = () => {
  const navigate = useNavigate();
  
  // Complete pagination navigation with all state management
  const pagination = useCompletePaginationNavigation(navigate, '/asset-categories');
  const {
    page,
    rowsPerPage,
    searchTerm,
    sortKey,
    sortDirection,
    filters,
    handlePageChange,
    handleRowsPerPageChange,
    handleSearchChange,
    handleSortChange,
    handleFilterChange,
    clearFilters: clearAllFilters,
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
    toListing,
    backToListing
  } = pagination;

  // Local state for column filters (for immediate UI updates and debouncing)
  const [localColumnSearch, setLocalColumnSearch] = useState({
    name: filters.name || '',
    parent_category: filters.parent_category || '',
  });

  const debouncedColumnSearchName = useDebounce(localColumnSearch.name, 500);
  const debouncedColumnSearchParentCategory = useDebounce(localColumnSearch.parent_category, 500);

  // Update URL parameters when debounced values change
  useEffect(() => {
    if (debouncedColumnSearchName !== (filters.name || '')) {
      handleFilterChange('name', debouncedColumnSearchName);
    }
  }, [debouncedColumnSearchName, filters.name, handleFilterChange]);

  useEffect(() => {
    if (debouncedColumnSearchParentCategory !== (filters.parent_category || '')) {
      handleFilterChange('parent_category', debouncedColumnSearchParentCategory);
    }
  }, [debouncedColumnSearchParentCategory, filters.parent_category, handleFilterChange]);
  
  const handleViewCategory = (id: string | number) => {
    toDetail(String(id));
  };

  const handleEditCategory = (id: string | number) => {
    toEdit(String(id));
  };

  const handleColumnFilterChange = (key: string, value: string) => {
    // Update local state immediately for UI responsiveness
    setLocalColumnSearch(prev => ({ ...prev, [key]: value }));
    // The debounced effect will update the URL parameters
  };

  const handleClearFilters = () => {
    // Clear both URL filters and local state
    clearAllFilters();
    setLocalColumnSearch({
      name: '',
      parent_category: '',
    });
  };

  const loadCategories = useCallback(async () => {
    const apiParams = getApiParams();
    // Add component-specific filter mappings
    if (debouncedColumnSearchName) {
      apiParams.name = debouncedColumnSearchName;
    }
    if (debouncedColumnSearchParentCategory) {
      apiParams.parent_category__name = debouncedColumnSearchParentCategory;
    }
    const data = await assetService.getAssetCategoriesPaginated(apiParams);
  }, [getApiParams, debouncedColumnSearchName, debouncedColumnSearchParentCategory]);
  
  return (
    <TableView
      page={page}
      rowsPerPage={rowsPerPage}
      onPageChange={handlePageChange}
      onRowsPerPageChange={handleRowsPerPageChange}
      headerDetails={[
        {
          key: 'name',
          label: 'Name',
          filterValue: localColumnSearch.name,
          onFilterChange: (value) => handleColumnFilterChange('name', value as string),
          // ...
        },
        {
          key: 'parent_category',
          label: 'Parent Category',
          filterValue: localColumnSearch.parent_category,
          onFilterChange: (value) => handleColumnFilterChange('parent_category', value as string),
          // ...
        }
      ]}
      // ...
    />
  );
};
```

### Form Component Updates

For edit/detail pages, update to use the return navigation:

```tsx
// Before
const handleCancel = () => {
  navigate('/asset-categories');
};

// After
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const { toListing, backToListing } = useCompletePaginationNavigation(navigate, '/asset-categories');

// For final navigation (after save/create operations)
const handleCancel = () => {
  toListing(); // Clears saved state after final action
};

// For back navigation (from detail/view pages)
const handleBack = () => {
  backToListing(); // Preserves saved state for potential future navigation
};
```

## Implementation Status

### ✅ Completed Implementations

### 1. Asset Categories (Complete Implementation)
- **Listing File**: `asset_management_system/frontend/src/components/assetCategories/AssetCategoryList/AssetCategoryList.tsx`
- **Detail File**: `asset_management_system/frontend/src/pages/AssetCategoryManagement/AssetCategoryDetail.tsx`
- **Base Path**: `/asset-categories`
- **Status**: ✅ **FULLY IMPLEMENTED** - Complete state preservation working with debounced column filters
- **Features**: Page, rowsPerPage, search, filters, sort all preserved, debounced column filters, proper back navigation

### 2. Asset Conditions (Previously Implemented)
- **File**: `asset_management_system/frontend/src/components/assetConditions/AssetConditionsList/AssetConditionsList.tsx`
- **Base Path**: `/asset-conditions`
- **Status**: ✅ Already implemented

### 🔄 Pending Implementations

### 3. Asset Management
- **File**: `asset_management_system/frontend/src/pages/AssetManagement/AssetList/AssetList.tsx`
- **Base Path**: `/assets`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/assets')`

### 4. Asset Disposal
- **File**: `asset_management_system/frontend/src/pages/AssetDisposal/AssetDisposalListPage.tsx`
- **Base Path**: `/asset-disposal`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/asset-disposal')`

### 5. Suppliers
- **File**: `asset_management_system/frontend/src/components/suppliers/SupplierList/SupplierList.tsx`
- **Base Path**: `/suppliers`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/suppliers')`

### 6. Audit Requests
- **File**: `asset_management_system/frontend/src/components/audit/AuditRequestList/AuditRequestList.tsx`
- **Base Path**: `/audit-requests`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/audit-requests')`

### 7. Schedule Management
- **File**: `asset_management_system/frontend/src/pages/ScheduleManagement/ScheduleListPage.tsx`
- **Base Path**: `/schedules`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/schedules')`

### 8. Floor Plans
- **File**: `asset_management_system/frontend/src/pages/FloorPlanManagement/FloorPlanListPage.tsx`
- **Base Path**: `/floor-plans`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/floor-plans')`

### 9. Depreciation Management
- **File**: `asset_management_system/frontend/src/pages/DepreciationManagement/DepreciationListPage.tsx`
- **Base Path**: `/depreciation`
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/depreciation')`

### 10. Reports (Various listing pages)
- Multiple report listing pages that may need similar treatment
- **Quick Setup**: `useCompletePaginationNavigation(navigate, '/reports/[specific-report]')`

## Quick Implementation Guide

### For Any Listing Page

1. **Replace imports**:
```tsx
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useDebounce } from '@/hooks/useDebounce'; // For column filters
import { useCallback } from 'react'; // Add this for performance
```

2. **Replace pagination state** (single line):
```tsx
const pagination = useCompletePaginationNavigation(navigate, '/your-base-path');
```

3. **Destructure what you need**:
```tsx
const {
  page, rowsPerPage, searchTerm, sortKey, sortDirection, filters,
  handlePageChange, handleRowsPerPageChange, handleSearchChange,
  handleSortChange, handleFilterChange, clearFilters, getApiParams,
  toDetail, toEdit, toCreate, toListing, backToListing
} = pagination;
```

4. **Handle column filters correctly with debouncing** (IMPORTANT for performance):
```tsx
// ✅ CORRECT - Use local state with debouncing for column filters
const [localColumnSearch, setLocalColumnSearch] = useState({
  name: filters.name || '',
  category: filters.category || '',
});

const debouncedColumnSearchName = useDebounce(localColumnSearch.name, 500);
const debouncedColumnSearchCategory = useDebounce(localColumnSearch.category, 500);

// Update URL parameters when debounced values change
useEffect(() => {
  if (debouncedColumnSearchName !== (filters.name || '')) {
    handleFilterChange('name', debouncedColumnSearchName);
  }
}, [debouncedColumnSearchName, filters.name, handleFilterChange]);

useEffect(() => {
  if (debouncedColumnSearchCategory !== (filters.category || '')) {
    handleFilterChange('category', debouncedColumnSearchCategory);
  }
}, [debouncedColumnSearchCategory, filters.category, handleFilterChange]);

// Column filter change handler
const handleColumnFilterChange = (key: string, value: string) => {
  // Update local state immediately for UI responsiveness
  setLocalColumnSearch(prev => ({ ...prev, [key]: value }));
  // The debounced effect will update the URL parameters
};

// Clear filters handler
const handleClearFilters = () => {
  // Clear both URL filters and local state
  clearFilters();
  setLocalColumnSearch({
    name: '',
    category: '',
  });
};
```

5. **Update API calls with useCallback**:
```tsx
const loadData = useCallback(async () => {
  try {
    setLoading(true);
    const apiParams = getApiParams();
    
    // Add component-specific mappings
    if (debouncedColumnSearchName) {
      apiParams.name = debouncedColumnSearchName;
    }
    if (debouncedColumnSearchCategory) {
      apiParams.category__name = debouncedColumnSearchCategory;
    }
    
    const data = await service.getData(apiParams, sortOrder);
    setData(data.results);
    setTotalCount(data.count);
  } catch (error) {
    setError('Failed to load data');
  } finally {
    setLoading(false);
  }
}, [getApiParams, debouncedColumnSearchName, debouncedColumnSearchCategory, sortKey, sortDirection]);

useEffect(() => {
  loadData();
}, [loadData]);
```

6. **Update navigation functions**:
```tsx
const handleView = (id) => toDetail(String(id));
const handleEdit = (id) => toEdit(String(id));
const handleCreate = () => toCreate();
```

### For Form/Detail Pages

1. **Add import**:
```tsx
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
```

2. **Initialize**:
```tsx
const { toListing, backToListing } = useCompletePaginationNavigation(navigate, '/your-base-path');
```

3. **Update cancel/back handlers**:
```tsx
// For final navigation (after save/create operations)
const handleCancel = () => toListing();
const handleSave = () => {
  // ... save logic
  toListing(); // Navigate back and clear saved state
};

// For back navigation (from detail/view pages)
const handleBack = () => backToListing(); // Preserves saved state
```

## Testing Checklist

After implementing complete auto pagination navigation, verify:

1. **No Infinite Loading**:
   - ✅ Page loads once and stops (no continuous loading)
   - ✅ Network tab shows single API call, not multiple repeated calls
   - ✅ No console errors about maximum update depth exceeded

2. **Complete State Preservation**:
   - Set page to 4, rowsPerPage to 5, add search term, apply filters, set sort
   - Click on an item to view/edit details
   - Click back/cancel button
   - Verify ALL state is preserved: Page 4, 5 rows per page, search term, filters, sort

3. **Debounced Column Filters**:
   - Type in column filter inputs
   - Verify API calls only happen after stopping typing for 500ms
   - Verify no API calls on every keystroke

4. **Clear Filters Functionality**:
   - Apply column filters
   - Click "Clear Filters" button
   - Verify all filter inputs are cleared and data refreshes

5. **URL State Management**:
   - Navigate to Page 4 with filters
   - Copy the URL and open in new tab
   - Verify the same state is loaded

6. **Browser Navigation**:
   - Use browser back/forward buttons
   - Verify state is preserved correctly

7. **Edit Flow**:
   - From Page 4 with 5 rows per page, click edit on an item
   - Click cancel button
   - Verify you return to Page 4 with 5 rows per page

8. **View Flow**:
   - From Page 4 with filters, click view on an item
   - Click back button
   - Verify you return to Page 4 with filters preserved

9. **Create Flow**:
   - From Page 4 with filters, click create new item
   - Save new item
   - Verify you return to the listing with preserved state

## Common Issues and Solutions

### Issue 1: TypeScript Errors
**Problem**: TypeScript compilation errors after adding imports
**Solution**: These are usually related to missing type declarations and don't affect runtime functionality

### Issue 2: State Not Preserved
**Problem**: Users still return to Page 1 with default rowsPerPage
**Solution**: Ensure you're using `useCompletePaginationNavigation` for complete state management, and use `backToListing()` for detail/view page navigation

### Issue 3: Filters Not Working
**Problem**: Column filters or search not working after implementation
**Solution**: Ensure you're mapping column filters correctly in the API call and using `handleFilterChange` for filter updates

### Issue 4: API Parameters Missing
**Problem**: Backend not receiving expected parameters
**Solution**: Use `getApiParams()` and add component-specific mappings as needed

### Issue 5: Performance Issues
**Problem**: Slow navigation or excessive re-renders
**Solution**: The utility is optimized, but ensure you're using the provided handlers directly without wrapping them

### Issue 6: Column Filters Trigger API on Every Keystroke
**Problem**: Column filters make API calls on every character typed
**Solution**: Use local state with debouncing as shown in the column filter implementation above

### Issue 7: Clear Filters Not Working
**Problem**: Clear filters button doesn't clear column filter inputs
**Solution**: Ensure you're clearing both URL filters and local state in the clear filters handler

## Advanced Configuration

### Custom Pagination Options
Configure default values for pagination:

```tsx
const pagination = useCompletePaginationNavigation(navigate, '/your-path', {
  defaultPage: 0,
  defaultRowsPerPage: 25,
  defaultSortDirection: 'asc',
  defaultSortKey: 'name'
});
```

### Component-Specific Filter Mappings
Handle backend-specific filter parameter names:

```tsx
const loadData = async () => {
  const apiParams = getApiParams();
  
  // Map frontend filter names to backend parameter names
  if (columnSearch.name) {
    apiParams.name = columnSearch.name;
  }
  if (columnSearch.parent_category) {
    apiParams.parent_category__name = columnSearch.parent_category;
  }
  
  const data = await service.getData(apiParams);
};
```

### Conditional Navigation
For complex scenarios where navigation depends on conditions:

```tsx
const handleView = (id: string | number, item: any) => {
  if (item.someCondition) {
    toDetail(String(id));
  } else {
    // Custom navigation logic
    navigate(`/special-path/${id}`);
  }
};
```

## Maintenance Notes

- **Consistency**: Always use `useCompletePaginationNavigation` for complete functionality
- **Navigation Types**: Use `toListing()` for final navigation (clears state), `backToListing()` for back navigation (preserves state)
- **Column Filters**: Always implement with local state and debouncing for performance
- **Testing**: Test complete state preservation after any changes
- **Documentation**: Update this guide when adding new listing pages
- **Performance**: The utility is optimized for minimal re-renders

## Support

For questions or issues with implementation:
1. Check the complete implementation in `AssetCategoryList.tsx` and `AssetCategoryDetail.tsx`
2. Review the utility code in `autoPaginationNavigation.ts`
3. Test with browser developer tools to debug URL state management
4. Verify API parameter mapping for component-specific filters

## Summary

The complete auto pagination navigation solution provides:

✅ **Complete State Preservation**: Page, rowsPerPage, search, filters, sort
✅ **URL-Based State Management**: Browser back/forward support
✅ **Minimal Code Changes**: Replace pagination state with single hook
✅ **Universal Pattern**: Same implementation across all listing pages
✅ **Performance Optimized**: Minimal re-renders and memory usage
✅ **Debounced Column Filters**: Prevents API calls on every keystroke
✅ **Proper Back Navigation**: Different navigation types for different scenarios

**Implementation Status**: Asset Categories fully implemented and tested with all features. Ready for rollout to all other listing pages.

---

**Last Updated**: 2026-04-06
**Version**: 3.0
**Status**: Complete solution implemented and tested for Asset Categories with debounced column filters and proper back navigation