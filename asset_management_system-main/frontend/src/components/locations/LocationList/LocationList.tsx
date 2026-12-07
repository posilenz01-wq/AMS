import React, { useState, useMemo, useEffect } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  IconButton,
  InputAdornment,
  MenuItem,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TableSortLabel,
  TextField,
  Tooltip,
} from '@mui/material';
import {
  Search as SearchIcon,
  Clear as ClearIcon,
  FilterList as FilterListIcon,
  Close as CloseIcon,
} from '@mui/icons-material';
import { Location } from '../../../types/asset.types';
import Images from '@/assets/Images';
import { LocationPaginatedResponse } from '@/store/api/companylocation';
import { useToast } from '@/components/common/Toast/ToastProvider';

interface LocationListProps {
  locationsData: LocationPaginatedResponse;
  page: number;
  rowsPerPage: number;
  onPageChange: (page: number) => void;
  onRowsPerPageChange: (rows: number) => void;
  onColumnSearchChange: (filters: ColumnSearch) => void;
  onSortChange: (field: LocationSortKey, direction: 'asc' | 'desc') => void;
  sortField: LocationSortKey;
  sortDirection: 'asc' | 'desc';
  onViewLocation: (id: string) => void;
  onEditLocation: (id: string) => void;
  onDeleteLocation?: (id: string) => void;
  loading?: boolean;
}

interface LocationWithChildren extends Location {
  children: LocationWithChildren[];
}

type ColumnSearch = {
  name: string;
  location_type: string;
  parent_location: string;
};
type ColumnKey = keyof ColumnSearch;
type LocationSortKey =
  | 'name'
  | 'location_type'
  | 'parent_location'
  | 'child_count'
  | 'asset_count';

const LocationList: React.FC<LocationListProps> = ({
  locationsData,
  page,
  rowsPerPage,
  onPageChange,
  onRowsPerPageChange,
  onColumnSearchChange,
  onSortChange,
  sortField,
  sortDirection,
  onViewLocation,
  onEditLocation,
  onDeleteLocation,
  loading = false,
}) => {
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [locationToDelete, setLocationToDelete] = useState<string | null>(null);
  const [expandedRows, setExpandedRows] = useState<Record<string, boolean>>({});
  const { showToast } = useToast();
  const [columnSearch, setColumnSearch] = useState<ColumnSearch>({
    name: '',
    location_type: '',
    parent_location: '',
  });
  const [activeSearchColumn, setActiveSearchColumn] =
    useState<ColumnKey | null>(null);

  const locations = locationsData?.results ?? [];

  const hasActiveFilters = useMemo(
    () => Object.values(columnSearch).some((value) => value.length > 0),
    [columnSearch]
  );

  useEffect(() => {
    const debounceId = window.setTimeout(() => {
      onColumnSearchChange(columnSearch);
    }, 400);

    return () => window.clearTimeout(debounceId);
  }, [columnSearch]);

  // Reset expansion on pagination
  useEffect(() => {
    setExpandedRows({});
  }, [page, rowsPerPage]);

  // Build hierarchical structure from flat locations array
  const hierarchicalLocations = useMemo(() => {
    const map: Record<string, LocationWithChildren> = {};
    locations.forEach((loc) => {
      map[loc.id] = { ...loc, children: [] };
    });

    const roots: LocationWithChildren[] = [];

    locations.forEach((loc) => {
      if (loc.parent_location && map[loc.parent_location]) {
        map[loc.parent_location].children.push(map[loc.id]);
      } else {
        roots.push(map[loc.id]);
      }
    });

    return roots;
  }, [locations]);

  const toggleExpand = (id: string) => {
    setExpandedRows((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleDeleteConfirm = async () => {
    if (locationToDelete && onDeleteLocation) {
      await onDeleteLocation(locationToDelete);
      showToast('Location deleted successfully', 'success');
    }
    setDeleteDialogOpen(false);
    setLocationToDelete(null);
  };

  const toggleSearch = (col: ColumnKey) =>
    setActiveSearchColumn((prev) => (prev === col ? null : col));
  const updateSearch = (col: ColumnKey, val: string) => {
    setColumnSearch((cs) => ({ ...cs, [col]: val }));
    onPageChange(0);
  };
  const clearSearch = (col: ColumnKey) => updateSearch(col, '');
  const stopSearchEdit = () => setActiveSearchColumn(null);

  const handleRequestSort = (property: LocationSortKey) => {
    const isAsc = sortField === property && sortDirection === 'asc';
    const nextDirection = isAsc ? 'desc' : 'asc';
    onSortChange(property, nextDirection);
    onPageChange(0);
  };

  const makeHeader = React.useCallback(
    (
      label: string,
      sortKey: LocationSortKey,
      searchKey?: ColumnKey,
      isSelect?: boolean
    ) => (
      <TableCell sx={{ minWidth: searchKey === 'name' ? 200 : 150 }}>
        {activeSearchColumn === searchKey && searchKey ? (
          isSelect ? (
            <Box display="flex" alignItems="center" gap={1}>
              <TextField
                select
                size="small"
                value={columnSearch[searchKey]}
                onChange={(e) => updateSearch(searchKey, e.target.value as string)}
                onBlur={stopSearchEdit}
                autoFocus
                sx={{ minWidth: 130, flex: 1 }}
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="true">Active</MenuItem>
                <MenuItem value="false">Inactive</MenuItem>
              </TextField>
              <IconButton
                size="small"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => {
                  clearSearch(searchKey);
                  stopSearchEdit();
                }}
              >
                <CloseIcon fontSize="small" />
              </IconButton>
            </Box>
          ) : (
            <TextField
              size="small"
              fullWidth
              placeholder={`Search ${label.toLowerCase()}...`}
              value={columnSearch[searchKey]}
              onChange={(e) => updateSearch(searchKey, e.target.value)}
              onBlur={stopSearchEdit}
              autoFocus
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    <Box display="flex" alignItems="center" gap={0.5}>
                      {columnSearch[searchKey] && (
                        <IconButton
                          size="small"
                          onMouseDown={(e) => e.preventDefault()}
                          onClick={() => clearSearch(searchKey)}
                        >
                          <ClearIcon fontSize="small" />
                        </IconButton>
                      )}
                    </Box>
                  </InputAdornment>
                ),
              }}
            />
          )
        ) : (
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <TableSortLabel
              active={sortField === sortKey}
              direction={sortField === sortKey ? sortDirection : 'asc'}
              onClick={() => handleRequestSort(sortKey)}
            >
              {label}
            </TableSortLabel>
            {searchKey && (
              <IconButton
                size="small"
                onClick={() => toggleSearch(searchKey)}
                color={columnSearch[searchKey] ? 'primary' : 'default'}
              >
                {isSelect ? (
                  <FilterListIcon fontSize="small" />
                ) : (
                  <SearchIcon fontSize="small" />
                )}
              </IconButton>
            )}
          </Box>
        )}
      </TableCell>
    ),
    [
      activeSearchColumn,
      columnSearch,
      sortField,
      sortDirection,
      toggleSearch,
      stopSearchEdit,
      clearSearch,
      updateSearch,
      handleRequestSort,
    ]
  );

  const handleClearFilters = () => {
    setColumnSearch({
      name: '',
      location_type: '',
      parent_location: '',
    });
    setActiveSearchColumn(null);
    onPageChange(0);
  };

  /* Recursive renderer */
  const renderRows = (nodes: LocationWithChildren[], depth = 0) =>
    nodes.map((node) => (
      <React.Fragment key={node.id}>
        <TableRow hover>
          <TableCell>
            <Box sx={{ display: 'flex', gap: 1, pl: depth * 4 }}>
              {node.children.length > 0 ? (
                <IconButton size="small" onClick={() => toggleExpand(node.id)}>
                  {expandedRows[node.id] ? '−' : '+'}
                </IconButton>
              ) : (
                <Box sx={{ width: 24 }} />
              )}
              <span>{node.name}</span>
            </Box>
          </TableCell>
          <TableCell>{node.location_type || '-'}</TableCell>
          <TableCell>
            <Chip
              label={`Level ${depth + 1}`}
              size="small"
              sx={{
                bgcolor: depth === 0 ? '#0d7462ff' : '#E5E7EB',
                color: depth === 0 ? '#fff' : '#111827',
                fontWeight: 500,
              }}
            />
          </TableCell>
          <TableCell>
            {depth === 0 ? '-' : node.parent_location_detail?.name ?? '-'}
          </TableCell>
          <TableCell>{node.child_count ?? 0}</TableCell>
          <TableCell>{node.asset_count ?? 0}</TableCell>
          <TableCell align='right' >
            <Tooltip title="View">
              <IconButton onClick={() => onViewLocation(node.id)}>
                <img src={Images.VIEW} width="20" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Edit">
              <IconButton onClick={() => onEditLocation(node.id)}>
                <img src={Images.EDIT} width="20" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Delete">
              <IconButton
                color="error"
                onClick={() => {
                  setLocationToDelete(node.id);
                  setDeleteDialogOpen(true);
                }}
              >
                <img src={Images.DELETE} width="20" />
              </IconButton>
            </Tooltip>
          </TableCell>
        </TableRow>

        {expandedRows[node.id] && node.children.length > 0 &&
          renderRows(node.children, depth + 1)}
      </React.Fragment>
    ));

  return (
    <>
      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : (
        <>
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'flex-end',
              mb: 2,
            }}
          >
            <Button
              variant="outlined"
              size="small"
              onClick={handleClearFilters}
              disabled={!hasActiveFilters}
              sx={{ display: 'flex', gap: 1 }}
            >
              <FilterListIcon fontSize="small" />
              Clear Filters
            </Button>
          </Box>
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  {makeHeader('Name', 'name', 'name')}
                  {makeHeader('Type', 'location_type', 'location_type')}
                  <TableCell>Level</TableCell>
                  {makeHeader('Parent', 'parent_location', 'parent_location')}
                  {makeHeader('Child Locations', 'child_count')}
                  {makeHeader('Assets', 'asset_count')}
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {locations.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} align="center">
                      No locations found
                    </TableCell>
                  </TableRow>
                ) : hierarchicalLocations.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} align="center">
                      Error building location hierarchy. Please check console for details.
                    </TableCell>
                  </TableRow>
                ) : (
                  renderRows(hierarchicalLocations)
                )}
              </TableBody>
            </Table>
          </TableContainer>

          <TablePagination
            component="div"
            count={locationsData?.count ?? 0}
            page={page}
            rowsPerPage={rowsPerPage}
            rowsPerPageOptions={[5, 10, 25, 50, 100]}
            onPageChange={(_, newPage) => onPageChange(newPage)}
            onRowsPerPageChange={(e) =>
              onRowsPerPageChange(parseInt(e.target.value, 10))
            }
          />
        </>
      )}

      <Dialog open={deleteDialogOpen} onClose={() => setDeleteDialogOpen(false)}>
        <DialogTitle>Confirm Location Deletion</DialogTitle>
        <DialogContent>
          <DialogContentText id="alert-dialog-description">
            Are you sure you want to delete this location? This action cannot be
            undone. Any child locations and assets associated with this location
            will be affected.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteDialogOpen(false)} color='primary'>Cancel</Button>
          <Button color="error" autoFocus onClick={handleDeleteConfirm}>
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default LocationList;
