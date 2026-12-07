import React, { useMemo } from 'react';
import {
  Container,
  Typography,
  Button,
  Alert,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import {
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';

import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import {
  useGetSitesQuery,
  useDeleteSiteMutation,
} from '../../store/api/siteApi';

import { Site } from '../../types/asset.types';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useToast } from '../../components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { hasActiveFilters } from '@/utils/helpers';

import { TanStackTableViewWithSchema } from '@/components/common/Table';

const SiteList: React.FC = () => {
  const navigate = useNavigate();

  const {
    page,
    rowsPerPage,
    searchTerm,
    sortKey,
    sortDirection,
    filters,
    handlePageChange,
    handleRowsPerPageChange,
    handleSortChange,
    handleFilterChange,
    clearFilters,
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/sites');

  const { showToast } = useToast();

  const apiParams = useMemo(() => {
    return { ...getApiParams(), cf: true };
  }, [getApiParams]);
  

  const {
    data: sitesData,
    isLoading,
    isFetching,
    error: queryError,
    refetch,
  } = useGetSitesQuery(apiParams);

  const [deleteSite, { isLoading: isDeleting }] =
    useDeleteSiteMutation();

  const sites = sitesData?.results || [];
  const totalCount = sitesData?.count || 0;

  const handleViewSite = (id: string | number) => {
    toDetail(String(id));
  };

  const handleEditSite = (id: string | number) => {
    toEdit(String(id));
  };

  const handleDeleteSite = async (
    id: string | number
  ) => {
    if (isDeleting) return;

    const site = sites.find(
      (item: Site) => String(item.id) === String(id)
    );

    try {
      await deleteSite({ id: String(id) }).unwrap();

      showToast(
        site
          ? `Site "${site.name}" has been deleted successfully.`
          : 'Site has been deleted successfully.',
        'success'
      );

      refetch();
    } catch (error: any) {
      const errorMessage =
        error?.data?.error ||
        error?.data?.message ||
        'Failed to delete site. Please try again.';

      showToast(errorMessage, 'error');
    }
  };

  const handleClearAllFilters = () => {
    clearFilters();
  };

  if (queryError) {
    return (
      <Container>
        <Typography color="error">
          Failed to load sites:{' '}
          {queryError instanceof Error
            ? queryError.message
            : 'Unknown error'}
        </Typography>
      </Container>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Sites</h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <div className="inlineFormContainer">
              <Button
                variant="outlined"
                color="primary"
                onClick={handleClearAllFilters}
                size="small"
                sx={{ ml: 2, height: 40 }}
                startIcon={<FilterListIcon />}
                disabled={!hasActiveFilters(filters)}
              >
                Clear Filters
              </Button>
            </div>
          </div>

          <div className="gridHeadRight">
            <PermissionButton
              module="site"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={toCreate}
              className="button button__solid--primary"
            >
              Add Site
            </PermissionButton>
          </div>
        </div>

        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            data={sites}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            handleView={handleViewSite}
            handleEdit={handleEditSite}
            handleDelete={handleDeleteSite}
            confirmDelete={{
              title: 'Delete Site',
              message:
                'Are you sure you want to delete this site? This action will mark it as deleted.',
            }}
            loading={isLoading || isFetching}
            permissionModule="site"
            entity="site"
            enableAPIConfig={true}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            fallbackHeaders={[]}
          />
        </div>
      </div>
    </div>
  );
};

export default SiteList;