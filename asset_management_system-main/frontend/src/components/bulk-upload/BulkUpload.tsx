import React, { useState, useEffect } from 'react';
import { Box, Typography } from '@mui/material';
import { useParams, useNavigate } from 'react-router-dom';
import BulkUploadTable from './BulkUploadTable';
import BulkUploadErrorPage from './BulkUploadErrorPage';
import {
  BulkUploadProps,
  BulkUploadMenuItem,
  BulkUploadFile,
  BulkAction,
} from './types';
import {
  fetchBulkUploadFiles,
  downloadTemplate,
  fetchUploadDetails,
} from './api';
import styles from './bulk-upload.module.scss';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

/**
 * Main container component for Bulk Upload functionality
 * Displays the bulk upload table for the selected type
 */
const BulkUpload: React.FC<BulkUploadProps> = ({
  pageName,
  menuItems,
  apiEndpoint,
  className = '',
}) => {
  const { type } = useParams<{ type: string }>();
  const navigate = useNavigate();
  
  const [activeMenuItem, setActiveMenuItem] = useState<BulkUploadMenuItem | null>(null);
  const [action, setAction] = useState<BulkAction>('add');
  const [files, setFiles] = useState<BulkUploadFile[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedErrorFile, setSelectedErrorFile] = useState<BulkUploadFile | null>(null);
  const [showErrorPage, setShowErrorPage] = useState(false);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [totalCount, setTotalCount] = useState(0);

  // Grid-customisation: sorting + filtering state (runtime table-config API)
  const [sortKey, setSortKey] = useState<string | undefined>(undefined);
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc');
  const [filters, setFilters] = useState<Record<string, unknown>>({});

  const handleSortChange = (key: string) => {
    setSortDirection((prevDir) =>
      sortKey === key ? (prevDir === 'asc' ? 'desc' : 'asc') : 'asc'
    );
    setSortKey(key);
    setPage(0);
  };

  // Supports both signatures used by the schema table:
  //   onFilterChange(key, value)  and  onFilterChange(updates)
  const handleFilterChange = (
    keyOrUpdates: string | Record<string, unknown>,
    value?: unknown
  ) => {
    setFilters((prev) => {
      const next = { ...prev };
      const apply = (k: string, v: unknown) => {
        if (v === null || v === undefined || v === '') {
          delete next[k];
        } else {
          next[k] = v;
        }
      };
      if (typeof keyOrUpdates === 'string') {
        apply(keyOrUpdates, value);
      } else {
        Object.entries(keyOrUpdates).forEach(([k, v]) => apply(k, v));
      }
      return next;
    });
    setPage(0);
  };

  // Set active menu item based on URL parameter
  useEffect(() => {
    const currentMenuItem = menuItems.find(item =>
      item.id === (type || menuItems[0]?.id)
    );

    if (currentMenuItem) {
      setActiveMenuItem(currentMenuItem);
      setAction('add'); // reset action when switching entity type

      // If no type in URL, navigate to first menu item
      if (!type && menuItems.length > 0) {
        navigate(`/bulk-upload/${menuItems[0].id}`);
      }
    }
  }, [type, menuItems, navigate]);

  // Fetch files from API when component mounts or active menu item changes
  useEffect(() => {
    if (activeMenuItem) {
      fetchFiles(activeMenuItem.id);
    } else {
      setFiles([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeMenuItem, page, rowsPerPage, sortKey, sortDirection, filters]);

  // Map endpoint entity to entitytype
  const mapEndpointToEntityType = (entityType: string): string => {
    switch (entityType.toLowerCase()) {
      case 'assets':
        return 'asset';
      case 'asset_images':
        return 'asset_images';
      case 'users':
        return 'user';
      case 'departments':
        return 'department';
      case 'locations':
        return 'location';
      case 'categories':
        return 'asset_category';
      case 'sites':
        return 'site';
      case 'supplier':
        return 'supplier';
      case 'manufacturer':
        return 'manufacturer';
      case 'model':
        return 'model';
      case 'asset_status':
        return 'asset_status';
      case 'asset_condition':
        return 'asset_condition';
      case 'reader':
        return 'reader';
      case 'vehicle':
        return 'vehicle';
      default:
        return entityType.slice(0, -1);
    }
  };

  // Fetch files from API
  const fetchFiles = async (menuItemId: string) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const mappedEntityType = mapEndpointToEntityType(menuItemId);
      // Build runtime table-config params (cf=true path): every active filter
      // key (e.g. "status", "file_name__icontains", "created_at__gte") plus
      // ordering. Without this the dropdown / text / date filters never reach
      // the API URL even though they're tracked in state.
      const extraParams: Record<string, unknown> = { ...filters };
      if (sortKey) {
        extraParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
      }
      const data = await fetchBulkUploadFiles(
        mappedEntityType,
        page + 1,
        rowsPerPage,
        extraParams,
      );
      setFiles(data.results ?? []);
      setTotalCount(data.count ?? 0);
    } catch (err) {
      console.error(`Error fetching files: ${menuItemId}`, err);
      setError('Failed to fetch files. Please try again.');
      setFiles([]);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle file upload - navigate to upload page, carrying the selected action
  const handleUpload = () => {
    if (!activeMenuItem) return;
    navigate(`/bulk-upload/${activeMenuItem.id}/upload`, { state: { action } });
  };

  // Handle template download
  const handleDownload = async () => {
    if (!activeMenuItem) return;

    try {
      const endpoint = `${apiEndpoint}/${activeMenuItem.id}`;
      await downloadTemplate(endpoint, action);
    } catch (err: unknown) {
      console.error('Error downloading template:', err);
      
      // Display more specific error message if available
      const errorMessage = (err as { response?: { data?: { message?: string; error?: string } } })?.response?.data?.message ||
                          (err as { response?: { data?: { message?: string; error?: string } } })?.response?.data?.error ||
                          'Failed to download template. Please try again.';
      
      setError(errorMessage);
    }
  };



  // Handle view error files
  const handleViewErrorFiles = async (file: BulkUploadFile) => {
    try {
      setIsLoading(true);
      const detailedData = await fetchUploadDetails(file.id);
      // Map the details response into the BulkUploadFile shape expected by the error page
      const mappedFile: BulkUploadFile = {
        ...file,
        ...(detailedData as Record<string, unknown>),
        // Prefer name from detailed response if available
        name: (detailedData as { name?: string }).name || file.name,
        // Ensure error details are always exposed under `errorData`
        errorData:
          (detailedData as { errorData?: unknown }).errorData ??
          (detailedData as { errors?: unknown }).errors ??
          detailedData,
      };
      setSelectedErrorFile(mappedFile);
      setShowErrorPage(true);
    } catch (err) {
      console.error('Error fetching upload details:', err);
      setError('Failed to fetch error details. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  // Handle back from error page
  const handleBackFromErrorPage = () => {
    setShowErrorPage(false);
    setSelectedErrorFile(null);
  };

  return (
    <Box className={`${styles.content} ${className}`}>
      {showErrorPage && selectedErrorFile ? (
        <BulkUploadErrorPage
          errorData={selectedErrorFile}
          onBack={handleBackFromErrorPage}
        />
      ) : (
        <>
          <Box className={styles.contentHeader}>
            <Typography variant="h4" component="h1">
              {pageName} {activeMenuItem ? `- ${activeMenuItem.name}` : ''}
            </Typography>
          </Box>
          
          {error && (
            <Box sx={{
              backgroundColor: '#FFECFC',
              color: '#9D0F41',
              p: 2,
              borderRadius: 1,
              mb: 2
            }}>
              <Typography>{error}</Typography>
            </Box>
          )}
          
          {/* Table */}
          <BulkUploadTable
            files={files}
            onUpload={handleUpload}
            onDownload={handleDownload}
            onViewErrorFiles={handleViewErrorFiles}
            isLoading={isLoading}
            hideDownloadTemplate={false}
            hideActionDropdown={activeMenuItem?.id === 'asset_images'}
            showMultiValueOption={
              !!activeMenuItem &&
              ['asset', 'location'].includes(mapEndpointToEntityType(activeMenuItem.id))
            }
            action={action}
            onActionChange={setAction}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            onPageChange={setPage}
            onRowsPerPageChange={(newRowsPerPage) => {
              setRowsPerPage(newRowsPerPage);
              setPage(0);
            }}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            onFilterChange={handleFilterChange}
            filterValues={filters}
          />
        </>
      )}
    </Box>
  );
};

export default BulkUpload;