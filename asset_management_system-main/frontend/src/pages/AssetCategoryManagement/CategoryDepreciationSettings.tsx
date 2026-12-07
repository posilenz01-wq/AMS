import React, { useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  CardHeader,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  TextField,
  Typography,
  Alert,
  CircularProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  FormControlLabel,
  Switch,
} from '@mui/material';
import Grid from '@mui/material/Grid';
import {
  Edit as EditIcon,
  Save as SaveIcon,
  Preview as PreviewIcon,
  PlayArrow as ApplyIcon,
  Category as CategoryIcon,
} from '@mui/icons-material';
import {
  useGetCategoryDepreciationParametersQuery,
  useUpdateCategoryDepreciationParametersMutation,
  useGetCategoryDepreciationSummaryQuery,
  usePreviewCategoryDefaultsApplicationMutation,
  useApplyCategoryDefaultsToAssetsMutation,
  CategoryDepreciationParameters,
} from '@/store/api/depreciationApi';
import { formatCurrency } from '@/utils/formatters';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
interface CategoryDepreciationSettingsProps {
  categoryId: string;
  categoryName: string;
}

const CategoryDepreciationSettings: React.FC<CategoryDepreciationSettingsProps> = ({
  categoryId,
  categoryName,
}) => {
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [previewDialogOpen, setPreviewDialogOpen] = useState(false);
  const [applyDialogOpen, setApplyDialogOpen] = useState(false);
  const [overrideExisting, setOverrideExisting] = useState(false);
  const [editParameters, setEditParameters] = useState<Partial<CategoryDepreciationParameters>>({});
  const [previewData, setPreviewData] = useState<any>(null);

  // API Hooks
  const {
    data: categoryParams,
    isLoading: paramsLoading,
    error: paramsError,
    refetch: refetchParams,
  } = useGetCategoryDepreciationParametersQuery(categoryId);

  const {
    data: categorySummary,
    isLoading: summaryLoading,
    refetch: refetchSummary,
  } = useGetCategoryDepreciationSummaryQuery(categoryId);

  const [updateCategoryParams] = useUpdateCategoryDepreciationParametersMutation();
  const [previewApplication] = usePreviewCategoryDefaultsApplicationMutation();
  const [applyDefaults] = useApplyCategoryDefaultsToAssetsMutation();

  const handleEditSave = async () => {
    try {
      await updateCategoryParams({
        categoryId,
        parameters: editParameters,
      }).unwrap();
      setEditDialogOpen(false);
      refetchParams();
      refetchSummary();
    } catch (error) {
      console.error('Failed to update category depreciation parameters:', error);
    }
  };

  const handlePreviewApplication = async () => {
    try {
      const preview = await previewApplication({
        categoryId,
      }).unwrap();
      setPreviewData(preview);
      setPreviewDialogOpen(true);
    } catch (error) {
      console.error('Failed to preview category defaults application:', error);
    }
  };

  const handleApplyDefaults = async () => {
    try {
      await applyDefaults({
        categoryId,
        override_existing: overrideExisting,
      }).unwrap();
      setApplyDialogOpen(false);
      setPreviewDialogOpen(false);
      refetchSummary();
    } catch (error) {
      console.error('Failed to apply category defaults:', error);
    }
  };

  const userdata = useGetCurrentUserQuery();
  const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
  const currencyLocale = 'en-' + currencyCode.slice(0, 2) || 'en-US';
    // Format currency
    const formatCurrency = (amount: number) => {
      return new Intl.NumberFormat(currencyLocale, {
        style: 'currency',
        currency: currencyCode,
      }).format(amount);
    };

  if (paramsLoading || summaryLoading) {
    return (
      <Box display="flex" justifyContent="center" p={3}>
        <CircularProgress />
      </Box>
    );
  }

  if (paramsError) {
    return (
      <Alert severity="error">
        Failed to load category depreciation data. Please try again.
      </Alert>
    );
  }

  return (
    <Box>
      {/* Header */}
      <Box sx={{ mb: 3, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Box sx={{ display: 'flex', alignItems: 'center',  gap: 1 }}>
          <CategoryIcon sx={{ fontSize: 28 }} />
          <Typography variant="h4" sx={{ fontWeight: 500, mt: 2 }}>
            Depreciation Settings: {categoryName}
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<EditIcon />}
          onClick={() => {
            setEditParameters(categoryParams || {});
            setEditDialogOpen(true);
          }}
        >
          Edit Defaults
        </Button>
      </Box>

      <Grid container spacing={3}>
        {/* Current Category Defaults */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Category Default Parameters" />
            <CardContent>
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <Typography variant="body2" color="textSecondary">
                    Default Depreciation Rate
                  </Typography>
                  <Typography variant="h6">
                    {categoryParams?.default_depreciation_rate || '--'}%
                  </Typography>
                </Grid>
                <Grid item xs={12}>
                  <Typography variant="body2" color="textSecondary">
                    Default Useful Life
                  </Typography>
                  <Typography variant="h6">
                    {categoryParams?.default_useful_life_years || '--'} years
                  </Typography>
                </Grid>
                <Grid item xs={12}>
                  <Typography variant="body2" color="textSecondary">
                    Default Residual Value
                  </Typography>
                  <Typography variant="h6">
                    {categoryParams?.default_residual_value_percentage || '--'}%
                  </Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Assets Summary */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Assets in Category" />
            <CardContent>
              <Grid container spacing={2}>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">
                    Total Assets
                  </Typography>
                  <Typography variant="h6">
                    {categorySummary?.assets_summary?.total_assets || 0}
                  </Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">
                    Using Category Rate
                  </Typography>
                  <Typography variant="h6">
                    {categorySummary?.assets_summary?.assets_using_category_rate || 0}
                  </Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">
                    Custom Rates
                  </Typography>
                  <Typography variant="h6">
                    {categorySummary?.assets_summary?.assets_with_custom_rate || 0}
                  </Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">
                    No Rate Set
                  </Typography>
                  <Typography variant="h6">
                    {categorySummary?.assets_summary?.assets_without_rate || 0}
                  </Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Actions */}
        <Grid item xs={12}>
          <Card>
            <CardHeader title="Apply Category Defaults" />
            <CardContent>
              <Typography variant="body2" color="textSecondary" paragraph>
                Apply the category default depreciation parameters to assets in this category.
              </Typography>
              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button
                  variant="outlined"
                  startIcon={<PreviewIcon />}
                  onClick={handlePreviewApplication}
                  disabled={!categoryParams?.default_depreciation_rate}
                >
                  Preview Application
                </Button>
                <Button
                  variant="contained"
                  startIcon={<ApplyIcon />}
                  onClick={() => setApplyDialogOpen(true)}
                  disabled={!categoryParams?.default_depreciation_rate}
                >
                  Apply to Assets
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Edit Parameters Dialog */}
      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Edit Category Default Depreciation Parameters</DialogTitle>
        <DialogContent>
          <Grid container spacing={3} sx={{ mt: 2 }}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Default Depreciation Rate (%)"
                type="number"
                value={editParameters.default_depreciation_rate || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    default_depreciation_rate: parseFloat(e.target.value) || null,
                  })
                }
                inputProps={{ min: 0, max: 100, step: 0.01 }}
                helperText="Annual depreciation rate as a percentage"
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Default Useful Life (Years)"
                type="number"
                value={editParameters.default_useful_life_years || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    default_useful_life_years: parseInt(e.target.value) || null,
                  })
                }
                inputProps={{ min: 1, step: 1 }}
                helperText="Expected useful life in years"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Default Residual Value (%)"
                type="number"
                value={editParameters.default_residual_value_percentage || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    default_residual_value_percentage: parseFloat(e.target.value) || null,
                  })
                }
                inputProps={{ min: 0, max: 100, step: 0.01 }}
                helperText="Residual value as percentage of purchase price"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleEditSave} variant="contained" startIcon={<SaveIcon />}>
            Save Changes
          </Button>
        </DialogActions>
      </Dialog>

      {/* Preview Application Dialog */}
      <Dialog open={previewDialogOpen} onClose={() => setPreviewDialogOpen(false)} maxWidth="lg" fullWidth>
        <DialogTitle>Preview Category Defaults Application</DialogTitle>
        <DialogContent>
          {previewData && (
            <Box>
              <Alert severity="info" sx={{ mb: 2 }}>
                Preview of changes that will be applied to assets in this category.
              </Alert>
              
              <Typography variant="h6" gutterBottom>
                Summary: {previewData.summary?.assets_to_update || 0} assets will be updated
              </Typography>
              
              <TableContainer component={Paper} sx={{ mt: 2 }}>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Asset Tag</TableCell>
                      <TableCell>Asset Name</TableCell>
                      <TableCell>Current Rate</TableCell>
                      <TableCell>New Rate</TableCell>
                      <TableCell>Current Residual</TableCell>
                      <TableCell>New Residual</TableCell>
                      <TableCell>Status</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {previewData.preview?.map((item: any) => (
                      <TableRow key={item.asset_id}>
                        <TableCell>{item.asset_tag}</TableCell>
                        <TableCell>{item.asset_name}</TableCell>
                        <TableCell>
                          {item.current_parameters.depreciation_rate || '--'}%
                        </TableCell>
                        <TableCell>
                          {item.new_parameters.depreciation_rate || '--'}%
                        </TableCell>
                        <TableCell>
                          {item.current_parameters.residual_value !== null && item.current_parameters.residual_value !== undefined
                            ? formatCurrency(item.current_parameters.residual_value)
                            : '--'}
                        </TableCell>
                        <TableCell>
                          {item.new_parameters.residual_value !== null && item.new_parameters.residual_value !== undefined
                            ? formatCurrency(item.new_parameters.residual_value)
                            : '--'}
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={item.will_be_updated ? 'Will Update' : 'No Change'}
                            color={item.will_be_updated ? 'primary' : 'default'}
                            size="small"
                          />
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreviewDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={() => setApplyDialogOpen(true)} 
            variant="contained" 
            startIcon={<ApplyIcon />}
            disabled={!previewData?.summary?.assets_to_update}
          >
            Apply Changes
          </Button>
        </DialogActions>
      </Dialog>

      {/* Apply Defaults Confirmation Dialog */}
      <Dialog open={applyDialogOpen} onClose={() => setApplyDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Confirm Apply Category Defaults</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will update depreciation parameters for {previewData?.summary?.assets_to_update || 0} assets.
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
            If enabled, this will override existing asset-level depreciation parameters.
            If disabled, only assets without existing parameters will be updated.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApplyDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleApplyDefaults} variant="contained" color="primary">
            Apply Changes
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default CategoryDepreciationSettings;