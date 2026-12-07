import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Link,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Alert,
  FormControlLabel,
  Switch,
  Typography,
} from '@mui/material';
import { PlayArrow as ApplyIcon } from '@mui/icons-material';
import Images from '@/assets/Images';
import styles from './AssetCategoryDetail.module.scss';
import assetService from '../../services/assetService';
import { AssetCategory } from '../../types/asset.types';
import {
  useApplyCategoryDefaultsToAssetsMutation,
} from '@/store/api/depreciationApi';
import { PermissionButton } from '@/components/common/PermissionButton';
import Button from '@/components/common/Button';
import CustomFieldsDisplay from '@/components/common/CustomFieldsDisplay';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const AssetCategoryDetailPage: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  // Use the complete pagination navigation hook
  const { backToListing, toEdit } = useCompletePaginationNavigation(navigate, '/asset-categories');

  const [category, setCategory] = useState<AssetCategory | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [applyDialogOpen, setApplyDialogOpen] = useState(false);
  const [overrideExisting, setOverrideExisting] = useState(false);

  // API Hooks
  const [applyDefaults] = useApplyCategoryDefaultsToAssetsMutation();

  useEffect(() => {
    if (id) {
      loadCategory(id);
    }
  }, [id]);

  const loadCategory = async (categoryId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getAssetCategoryById(categoryId);
      setCategory(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load asset category details');
      console.error('Error loading asset category:', err);
    }
  };

  const handleEdit = () => {
    toEdit(id!);
  };

  const handleViewHistory = () => {
    navigate(`/asset-categories/history/${id}`);
  };

  const handleApplyDefaults = async () => {
    try {
      await applyDefaults({
        categoryId: id!,
        override_existing: overrideExisting,
      }).unwrap();
      setApplyDialogOpen(false);
      // Show success message or refresh data if needed
      console.log('Category defaults applied successfully');
    } catch (error) {
      console.error('Failed to apply category defaults:', error);
    }
  };

  const hasDefaultParameters = () => {
    const extendedCategory = category as AssetCategory & {
      default_depreciation_rate?: string;
      default_useful_life_years?: number;
      default_residual_value_percentage?: string;
    };
    return extendedCategory?.default_depreciation_rate ||
           extendedCategory?.default_useful_life_years ||
           extendedCategory?.default_residual_value_percentage;
  };

  // Show loading state
  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <div>Loading...</div>
      </Box>
    );
  }

  // Show error state
  if (error || !category) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Error
        </h3>
        <div>Failed to load asset category details</div>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={() => backToListing()} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Asset Category View
      </h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft"></div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton
                  module="asset_category"
                  permissionAction="edit"
                  variant="contained"
                  color="primary"
                  onClick={handleEdit}
                  className="button button__solid--primary"
                >
                  Edit
                </PermissionButton>
              </li>
              <li>
                <Button
                  variant="outlined"
                  color="primary"
                  onClick={handleViewHistory}
                  className="button button__outlined--secondary"
                >
                  View History
                </Button>
              </li>
            </ul>
          </div>
        </div>
        <div className="gridWrapper">
          <div className={`${styles.categoryDetWrapper}`}>
            <div className={`${styles.categoryDetContainer} bordered r10`}>
              <h4>{category.name}</h4>
              <section className={`border_bottom ${styles.categoryBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">{category.description || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Parent Category</label>
                    <h5 className="body1">
                      {category.parent_category_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Category Hierarchy</label>
                    <h5 className="body1">
                      {(
                        category as AssetCategory & {
                          category_hierarchy?: string | null;
                        }
                      ).category_hierarchy || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Child Categories</label>
                    <h5 className="body1">{category.child_count || '0'}</h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <h5 className="mb_20">Category Default Parameters</h5>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Default Depreciation Rate</label>
                    <h5 className="body1">
                      {(
                        category as AssetCategory & {
                          default_depreciation_rate?: string;
                        }
                      ).default_depreciation_rate
                        ? `${(category as AssetCategory & { default_depreciation_rate?: string }).default_depreciation_rate}%`
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Default Useful Life</label>
                    <h5 className="body1">
                      {(
                        category as AssetCategory & {
                          default_useful_life_years?: number;
                        }
                      ).default_useful_life_years
                        ? `${(category as AssetCategory & { default_useful_life_years?: number }).default_useful_life_years} years`
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Default Residual Value</label>
                    <h5 className="body1">
                      {(
                        category as AssetCategory & {
                          default_residual_value_percentage?: string;
                        }
                      ).default_residual_value_percentage
                        ? `${(category as AssetCategory & { default_residual_value_percentage?: string }).default_residual_value_percentage}%`
                        : '--'}
                    </h5>
                  </div>
                </div>
                <div className="d_flex wrap mt_20">
                  <div className="col_100">
                    <Button
                      variant="contained"
                      startIcon={<ApplyIcon />}
                      onClick={() => setApplyDialogOpen(true)}
                      disabled={!hasDefaultParameters()}
                      className="button button__solid--primary"
                    >
                      Apply to Assets
                    </Button>
                  </div>
                </div>
              </section>

              <CustomFieldsDisplay
                customFields={category.custom_fields_detail || {}}
                sectionClassName="border_bottom pb_30 pt_30"
                entityType='asset_category'
              />

              <section className="pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {category.created_at
                        ? new Date(category.created_at).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {category.created_by_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {category.updated_at
                        ? new Date(category.updated_at).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {category.updated_by_detail?.name || '--'}
                    </h5>
                  </div>
                </div>
              </section>
            </div>
          </div>
        </div>
      </div>

      {/* Apply Defaults Confirmation Dialog */}
      <Dialog
        open={applyDialogOpen}
        onClose={() => setApplyDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Confirm Apply Category Defaults</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will update depreciation parameters for assets in this category
            using the default values.
          </Alert>

          <FormControlLabel
            control={
              <Switch
                checked={overrideExisting}
                onChange={(e) => setOverrideExisting(e.target.checked)}
              />
            }
            label="Override existing asset-level parameters"
          />

          <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
            If enabled, this will override existing asset-level depreciation
            parameters. If disabled, only assets without existing parameters
            will be updated.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApplyDialogOpen(false)} variant="outlined">
            Cancel
          </Button>
          <Button
            onClick={handleApplyDefaults}
            variant="contained"
            color="primary"
          >
            Apply Changes
          </Button>
        </DialogActions>
      </Dialog>
    </div>
  );
};

export default AssetCategoryDetailPage;
