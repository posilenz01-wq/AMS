import React, { useMemo } from "react";
import { Button } from "@mui/material";

import {
  Add as AddIcon,
} from '@mui/icons-material';

import { useNavigate } from "react-router-dom";

import { useToast } from "@/components/common/Toast/ToastProvider";
import { PAGE_SIZE_OPTIONS } from "@/config/constants";

import { TanStackTableViewWithSchema } from "@/components/common/Table";
import assetTagTemplateHeaders from "./AssetTagTemplateHeaders";

import {
  useDeleteAssetTagTemplateMutation,
  useGetAssetTagTemplatesQuery,
} from "@/store/api/assetApi";

import { useCompletePaginationNavigation } from "@/utils/autoPaginationNavigation";

const AssetTagTemplateList: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();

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
    toNew,
    toEdit,
    toDetail,
  } = useCompletePaginationNavigation(
    navigate,
    "/asset-tag-template"
  );

  const queryParams = useMemo(() => {
    const params: Record<string, any> = {
      page: page + 1,
      limit: rowsPerPage,
    };

    if (searchTerm) params.search = searchTerm;

    if (sortKey) {
      params.ordering =
        sortDirection === "desc"
          ? `-${sortKey}`
          : sortKey;
    }

    Object.entries(filters).forEach(([k, v]) => {
      if (v !== "" && v !== null && v !== undefined) {
        params[k] = v;
      }
    });

    return params;
  }, [
    page,
    rowsPerPage,
    searchTerm,
    sortKey,
    sortDirection,
    filters,
  ]);

  const {
    data,
    isLoading,
    isFetching,
    refetch,
    error,
  } = useGetAssetTagTemplatesQuery(queryParams);

  const [deleteTemplate] =
    useDeleteAssetTagTemplateMutation();

  const handleDelete = async (
    id: string | number
  ) => {
    try {
      await deleteTemplate(String(id)).unwrap();

      showToast(
        "Template deleted successfully",
        "success"
      );

      refetch();
    } catch {
      showToast(
        "Failed to delete template",
        "error"
      );
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Tag Templates</h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft"></div>
          <div className="gridHeadRight">
            <div className="inlineFormContainer">
              <Button
                variant="contained"
                color="primary"
                startIcon={<AddIcon />}
                onClick={() => toNew()}
                sx={{ mr: 2 }}
              >
                Add Tag Template
              </Button>
            </div>
          </div>
        </div>
        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            entity="asset_tag_template"
            data={data?.results ?? []}
            loading={isLoading || isFetching}
            totalCount={data?.count ?? 0}
            page={page}
            rowsPerPage={rowsPerPage}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            fallbackHeaders={assetTagTemplateHeaders}
            handleView={toDetail}
            handleEdit={toEdit}
            handleDelete={handleDelete}
            permissionModule="asset"
            confirmDelete={{
              title: "Delete Template",
              message:
                "Are you sure you want to delete this template?",
            }}
          />
        </div>
      </div>
    </div>
  );
};

export default AssetTagTemplateList;