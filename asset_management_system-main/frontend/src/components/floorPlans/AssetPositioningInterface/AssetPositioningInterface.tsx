import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Button,
  IconButton,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Checkbox,
  Tooltip,
  Alert,
  LinearProgress,
  CircularProgress,
  Tabs,
  Tab,
  Badge,
  Switch,
  FormControlLabel,
  Autocomplete,
  Slider,
  Divider,
} from '@mui/material';
import {
  MyLocation,
  LocationOn,
  AutoFixHigh,
  Refresh,
  FilterList,
  Visibility,
  Edit,
  Delete,
  Add,
  DragIndicator,
  CheckCircle,
  Error,
  Warning,
  Info,
  Search,
  Clear,
  GetApp,
  Publish,
  Settings,
  Analytics,
} from '@mui/icons-material';
// Removed react-beautiful-dnd dependency - using simple list instead
import {
  FloorPlanAssetPosition,
  FloorPlanPolygon,
  AssetPositionCreateInput,
  AssetPositionUpdateInput,
  AssetPositionFilters,
} from '../../../types/floorPlanIntegration.types';
import { FloorPlan } from '../../../types/floorPlan.types';
import floorPlanIntegrationService from '../../../services/floorPlanIntegrationService';
import toast from '../../../utils/toast';

interface AssetPositioningInterfaceProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index }) => (
  <div hidden={value !== index} style={{ paddingTop: 16 }}>
    {value === index && children}
  </div>
);

interface Asset {
  id: string;
  name: string;
  asset_tag: string;
  category: string;
  location?: string;
  epc_id?: string;
}

const AssetPositioningInterface: React.FC<AssetPositioningInterfaceProps> = ({
  floorPlan,
  onClose,
}) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');
  const [tabValue, setTabValue] = useState(0);

  // Data state
  const [assetPositions, setAssetPositions] = useState<FloorPlanAssetPosition[]>([]);
  const [polygons, setPolygons] = useState<FloorPlanPolygon[]>([]);
  const [availableAssets, setAvailableAssets] = useState<Asset[]>([]);
  const [selectedAssets, setSelectedAssets] = useState<string[]>([]);

  // Filter state
  const [filters, setFilters] = useState<AssetPositionFilters>({
    floor_plan: floorPlan.id,
    page: 1,
    limit: 50,
    ordering: 'asset__name',
  });

  // Dialog state
  const [positionDialog, setPositionDialog] = useState<{
    open: boolean;
    position?: FloorPlanAssetPosition;
    asset?: Asset;
  }>({ open: false });

  const [bulkPositionDialog, setBulkPositionDialog] = useState<{
    open: boolean;
    assets: Asset[];
  }>({ open: false, assets: [] });

  const [autoPositionDialog, setAutoPositionDialog] = useState<{
    open: boolean;
    settings: {
      algorithm: 'grid' | 'random' | 'polygon_center';
      spacing: number;
      respectPolygons: boolean;
      avoidOverlap: boolean;
    };
  }>({
    open: false,
    settings: {
      algorithm: 'grid',
      spacing: 50,
      respectPolygons: true,
      avoidOverlap: true,
    },
  });

  // UI state
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedPolygon, setSelectedPolygon] = useState<string>('');
  const [showUnpositioned, setShowUnpositioned] = useState(false);
  const [showAutoPositioned, setShowAutoPositioned] = useState(true);

  useEffect(() => {
    loadData();
  }, [filters, floorPlan.id]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError('');

      const [positionsResponse, polygonsResponse, assetsResponse] = await Promise.all([
        floorPlanIntegrationService.getAssetPositions(floorPlan.id, filters),
        floorPlanIntegrationService.getPolygons(floorPlan.id),
        // Mock API call for available assets - replace with actual API
        Promise.resolve({
          data: {
            results: [
              { id: '1', name: 'Laptop Dell XPS', asset_tag: 'LT001', category: 'IT Equipment', epc_id: 'EPC001' },
              { id: '2', name: 'Office Chair', asset_tag: 'CH001', category: 'Furniture', epc_id: 'EPC002' },
              { id: '3', name: 'Projector Sony', asset_tag: 'PJ001', category: 'AV Equipment', epc_id: 'EPC003' },
            ]
          }
        }),
      ]);

      setAssetPositions(positionsResponse.results);
      setPolygons(polygonsResponse.results);
      setAvailableAssets(assetsResponse.data.results);
    } catch (err) {
      console.error('Failed to load positioning data:', err);
      setError('Failed to load positioning data');
      toast.error('Failed to load positioning data');
    } finally {
      setLoading(false);
    }
  };

  const handleCreatePosition = async (positionData: AssetPositionCreateInput) => {
    try {
      const newPosition = await floorPlanIntegrationService.createAssetPosition(floorPlan.id, positionData);
      setAssetPositions(prev => [...prev, newPosition]);
      toast.success('Asset positioned successfully');
      setPositionDialog({ open: false });
    } catch (error) {
      console.error('Failed to create position:', error);
      toast.error('Failed to position asset');
    }
  };

  const handleUpdatePosition = async (positionId: string, positionData: AssetPositionUpdateInput) => {
    try {
      const updatedPosition = await floorPlanIntegrationService.updateAssetPosition(floorPlan.id, positionId, positionData);
      setAssetPositions(prev => prev.map(pos => pos.id === positionId ? updatedPosition : pos));
      toast.success('Asset position updated successfully');
      setPositionDialog({ open: false });
    } catch (error) {
      console.error('Failed to update position:', error);
      toast.error('Failed to update asset position');
    }
  };

  const handleDeletePosition = async (positionId: string) => {
    try {
      await floorPlanIntegrationService.deleteAssetPosition(floorPlan.id, positionId);
      setAssetPositions(prev => prev.filter(pos => pos.id !== positionId));
      toast.success('Asset position removed successfully');
    } catch (error) {
      console.error('Failed to delete position:', error);
      toast.error('Failed to remove asset position');
    }
  };

  const handleAutoPosition = async () => {
    try {
      const result = await floorPlanIntegrationService.autoPositionAssets(
        floorPlan.id,
        selectedAssets.length > 0 ? selectedAssets : undefined
      );
      
      setAssetPositions(prev => [...prev, ...result.results]);
      toast.success(`Auto-positioned ${result.positioned} assets successfully`);
      
      if (result.failed > 0) {
        toast.warning(`Failed to position ${result.failed} assets`);
      }
      
      setAutoPositionDialog({ open: false, settings: autoPositionDialog.settings });
      setSelectedAssets([]);
    } catch (error) {
      console.error('Failed to auto-position assets:', error);
      toast.error('Failed to auto-position assets');
    }
  };

  const handleBulkUpdate = async (positions: Array<{ id: string; position_x: number; position_y: number; polygon?: string }>) => {
    try {
      const result = await floorPlanIntegrationService.bulkUpdateAssetPositions(floorPlan.id, positions);
      toast.success(`Updated ${result.updated} positions successfully`);
      
      if (result.failed > 0) {
        toast.warning(`Failed to update ${result.failed} positions`);
      }
      
      loadData();
    } catch (error) {
      console.error('Failed to bulk update positions:', error);
      toast.error('Failed to bulk update positions');
    }
  };

  // Removed drag-and-drop functionality

  const getFilteredPositions = () => {
    let filtered = assetPositions;

    if (searchTerm) {
      filtered = filtered.filter(pos =>
        pos.asset_details?.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        pos.asset_details?.asset_tag.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    if (selectedPolygon) {
      filtered = filtered.filter(pos => pos.polygon === selectedPolygon);
    }

    if (!showAutoPositioned) {
      filtered = filtered.filter(pos => !pos.is_auto_positioned);
    }

    return filtered;
  };

  const getUnpositionedAssets = () => {
    const positionedAssetIds = assetPositions.map(pos => pos.asset);
    return availableAssets.filter(asset => !positionedAssetIds.includes(asset.id));
  };

  const renderPositionsTable = () => (
    <TableContainer component={Paper}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell padding="checkbox">
              <Checkbox
                indeterminate={selectedAssets.length > 0 && selectedAssets.length < assetPositions.length}
                checked={selectedAssets.length === assetPositions.length}
                onChange={(e) => {
                  if (e.target.checked) {
                    setSelectedAssets(assetPositions.map(pos => pos.asset));
                  } else {
                    setSelectedAssets([]);
                  }
                }}
              />
            </TableCell>
            <TableCell>Asset</TableCell>
            <TableCell>Position</TableCell>
            <TableCell>Polygon</TableCell>
            <TableCell>Type</TableCell>
            <TableCell>Confidence</TableCell>
            <TableCell>Actions</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {getFilteredPositions().map((position) => (
            <TableRow key={position.id}>
              <TableCell padding="checkbox">
                <Checkbox
                  checked={selectedAssets.includes(position.asset)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelectedAssets(prev => [...prev, position.asset]);
                    } else {
                      setSelectedAssets(prev => prev.filter(id => id !== position.asset));
                    }
                  }}
                />
              </TableCell>
              <TableCell>
                <Box>
                  <Typography variant="body2" fontWeight="bold">
                    {position.asset_details?.name || position.asset}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {position.asset_details?.asset_tag}
                  </Typography>
                </Box>
              </TableCell>
              <TableCell>
                <Typography variant="body2">
                  ({Math.round(position.position_x)}, {Math.round(position.position_y)})
                </Typography>
              </TableCell>
              <TableCell>
                {position.polygon_details ? (
                  <Chip
                    label={position.polygon_details.name}
                    size="small"
                    variant="outlined"
                  />
                ) : (
                  <Typography variant="body2" color="textSecondary">
                    No polygon
                  </Typography>
                )}
              </TableCell>
              <TableCell>
                <Chip
                  label={position.is_auto_positioned ? 'Auto' : 'Manual'}
                  size="small"
                  color={position.is_auto_positioned ? 'primary' : 'default'}
                />
              </TableCell>
              <TableCell>
                {position.positioning_confidence && (
                  <Box display="flex" alignItems="center" gap={1}>
                    <LinearProgress
                      variant="determinate"
                      value={position.positioning_confidence * 100}
                      sx={{ width: 60, height: 6 }}
                    />
                    <Typography variant="caption">
                      {Math.round(position.positioning_confidence * 100)}%
                    </Typography>
                  </Box>
                )}
              </TableCell>
              <TableCell>
                <Box display="flex" gap={1}>
                  <Tooltip title="Edit Position">
                    <IconButton
                      size="small"
                      onClick={() => setPositionDialog({ open: true, position })}
                    >
                      <Edit />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="View on Floor Plan">
                    <IconButton size="small">
                      <Visibility />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Remove Position">
                    <IconButton
                      size="small"
                      color="error"
                      onClick={() => handleDeletePosition(position.id)}
                    >
                      <Delete />
                    </IconButton>
                  </Tooltip>
                </Box>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );

  const renderUnpositionedAssets = () => {
    const unpositioned = getUnpositionedAssets();
    
    return (
      <div>
        {unpositioned.map((asset) => (
          <Card key={asset.id} sx={{ mb: 1 }}>
            <CardContent sx={{ py: 1 }}>
              <Box display="flex" alignItems="center" gap={2}>
                <DragIndicator color="action" />
                <Box flex={1}>
                  <Typography variant="body2" fontWeight="bold">
                    {asset.name}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {asset.asset_tag} • {asset.category}
                  </Typography>
                </Box>
                <Button
                  size="small"
                  startIcon={<MyLocation />}
                  onClick={() => setPositionDialog({ open: true, asset })}
                >
                  Position
                </Button>
              </Box>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height="400px">
        <CircularProgress />
        <Typography variant="body2" sx={{ ml: 2 }}>
          Loading asset positioning interface...
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          Asset Positioning - {floorPlan.name}
        </Typography>
        <Box display="flex" gap={2}>
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={loadData}
          >
            Refresh
          </Button>
          <Button
            variant="contained"
            startIcon={<AutoFixHigh />}
            onClick={() => setAutoPositionDialog({ ...autoPositionDialog, open: true })}
            disabled={selectedAssets.length === 0 && getUnpositionedAssets().length === 0}
          >
            Auto Position
          </Button>
        </Box>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={3}>
              <TextField
                fullWidth
                size="small"
                placeholder="Search assets..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: <Search color="action" />,
                  endAdornment: searchTerm && (
                    <IconButton size="small" onClick={() => setSearchTerm('')}>
                      <Clear />
                    </IconButton>
                  ),
                }}
              />
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Polygon</InputLabel>
                <Select
                  value={selectedPolygon}
                  onChange={(e) => setSelectedPolygon(e.target.value)}
                  label="Polygon"
                >
                  <MenuItem value="">All Polygons</MenuItem>
                  {polygons.map(polygon => (
                    <MenuItem key={polygon.id} value={polygon.id}>
                      {polygon.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControlLabel
                control={
                  <Switch
                    checked={showAutoPositioned}
                    onChange={(e) => setShowAutoPositioned(e.target.checked)}
                  />
                }
                label="Show Auto-positioned"
              />
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControlLabel
                control={
                  <Switch
                    checked={showUnpositioned}
                    onChange={(e) => setShowUnpositioned(e.target.checked)}
                  />
                }
                label="Show Unpositioned"
              />
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Statistics */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Total Positioned
              </Typography>
              <Typography variant="h4">
                {assetPositions.length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Auto-positioned
              </Typography>
              <Typography variant="h4" color="primary">
                {assetPositions.filter(pos => pos.is_auto_positioned).length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Manual
              </Typography>
              <Typography variant="h4" color="secondary">
                {assetPositions.filter(pos => !pos.is_auto_positioned).length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Unpositioned
              </Typography>
              <Typography variant="h4" color="error">
                {getUnpositionedAssets().length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Tabs */}
      <Paper>
        <Tabs
          value={tabValue}
          onChange={(_, newValue) => setTabValue(newValue)}
          indicatorColor="primary"
          textColor="primary"
        >
          <Tab
            label={
              <Badge badgeContent={assetPositions.length} color="primary">
                Positioned Assets
              </Badge>
            }
          />
          <Tab
            label={
              <Badge badgeContent={getUnpositionedAssets().length} color="error">
                Unpositioned Assets
              </Badge>
            }
          />
          <Tab label="Bulk Operations" />
        </Tabs>

        <TabPanel value={tabValue} index={0}>
          {loading && <LinearProgress />}
          {renderPositionsTable()}
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          <Box p={2}>
            <Typography variant="h6" gutterBottom>
              Unpositioned Assets ({getUnpositionedAssets().length})
            </Typography>
            <Typography variant="body2" color="textSecondary" paragraph>
              Drag and drop assets to reorder, or click "Position" to manually place them on the floor plan.
            </Typography>
            {renderUnpositionedAssets()}
          </Box>
        </TabPanel>

        <TabPanel value={tabValue} index={2}>
          <Box p={2}>
            <Typography variant="h6" gutterBottom>
              Bulk Operations
            </Typography>
            <Grid container spacing={2}>
              <Grid item xs={12} md={6}>
                <Button
                  fullWidth
                  variant="outlined"
                  startIcon={<GetApp />}
                  onClick={() => {
                    // Export positions logic
                    toast.info('Export functionality coming soon');
                  }}
                >
                  Export Positions
                </Button>
              </Grid>
              <Grid item xs={12} md={6}>
                <Button
                  fullWidth
                  variant="outlined"
                  startIcon={<Publish />}
                  onClick={() => {
                    // Import positions logic
                    toast.info('Import functionality coming soon');
                  }}
                >
                  Import Positions
                </Button>
              </Grid>
            </Grid>
          </Box>
        </TabPanel>
      </Paper>

      {/* Position Dialog */}
      <Dialog
        open={positionDialog.open}
        onClose={() => setPositionDialog({ open: false })}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>
          {positionDialog.position ? 'Edit Asset Position' : 'Position Asset'}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
            <TextField
              label="Asset"
              value={positionDialog.position?.asset_details?.name || positionDialog.asset?.name || ''}
              disabled
              fullWidth
            />
            <Grid container spacing={2}>
              <Grid item xs={6}>
                <TextField
                  label="X Position"
                  type="number"
                  fullWidth
                  defaultValue={positionDialog.position?.position_x || 0}
                />
              </Grid>
              <Grid item xs={6}>
                <TextField
                  label="Y Position"
                  type="number"
                  fullWidth
                  defaultValue={positionDialog.position?.position_y || 0}
                />
              </Grid>
            </Grid>
            <FormControl fullWidth>
              <InputLabel>Polygon</InputLabel>
              <Select
                defaultValue={positionDialog.position?.polygon || ''}
                label="Polygon"
              >
                <MenuItem value="">No polygon</MenuItem>
                {polygons.map(polygon => (
                  <MenuItem key={polygon.id} value={polygon.id}>
                    {polygon.name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControlLabel
              control={
                <Switch
                  defaultChecked={positionDialog.position?.is_auto_positioned || false}
                />
              }
              label="Auto-positioned"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPositionDialog({ open: false })}>
            Cancel
          </Button>
          <Button
            onClick={() => {
              // Handle create/update position with form data
              const positionData = {
                floor_plan: floorPlan.id,
                asset: positionDialog.asset?.id || positionDialog.position?.asset || '',
                position_x: 100, // Get from form
                position_y: 100, // Get from form
                polygon: '', // Get from form
                is_auto_positioned: false, // Get from form
              };

              if (positionDialog.position) {
                handleUpdatePosition(positionDialog.position.id, positionData);
              } else {
                handleCreatePosition(positionData);
              }
            }}
            variant="contained"
          >
            {positionDialog.position ? 'Update' : 'Position'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Auto Position Dialog */}
      <Dialog
        open={autoPositionDialog.open}
        onClose={() => setAutoPositionDialog({ ...autoPositionDialog, open: false })}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Auto Position Assets</DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
            <FormControl fullWidth>
              <InputLabel>Algorithm</InputLabel>
              <Select
                value={autoPositionDialog.settings.algorithm}
                onChange={(e) => setAutoPositionDialog(prev => ({
                  ...prev,
                  settings: { ...prev.settings, algorithm: e.target.value as any }
                }))}
                label="Algorithm"
              >
                <MenuItem value="grid">Grid Layout</MenuItem>
                <MenuItem value="random">Random Placement</MenuItem>
                <MenuItem value="polygon_center">Polygon Centers</MenuItem>
              </Select>
            </FormControl>
            
            <Box>
              <Typography gutterBottom>Spacing: {autoPositionDialog.settings.spacing}px</Typography>
              <Slider
                value={autoPositionDialog.settings.spacing}
                onChange={(_, value) => setAutoPositionDialog(prev => ({
                  ...prev,
                  settings: { ...prev.settings, spacing: value as number }
                }))}
                min={20}
                max={200}
                step={10}
              />
            </Box>

            <FormControlLabel
              control={
                <Switch
                  checked={autoPositionDialog.settings.respectPolygons}
                  onChange={(e) => setAutoPositionDialog(prev => ({
                    ...prev,
                    settings: { ...prev.settings, respectPolygons: e.target.checked }
                  }))}
                />
              }
              label="Respect polygon boundaries"
            />

            <FormControlLabel
              control={
                <Switch
                  checked={autoPositionDialog.settings.avoidOverlap}
                  onChange={(e) => setAutoPositionDialog(prev => ({
                    ...prev,
                    settings: { ...prev.settings, avoidOverlap: e.target.checked }
                  }))}
                />
              }
              label="Avoid overlapping positions"
            />

            <Alert severity="info">
              {selectedAssets.length > 0 
                ? `Will auto-position ${selectedAssets.length} selected assets`
                : `Will auto-position ${getUnpositionedAssets().length} unpositioned assets`
              }
            </Alert>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAutoPositionDialog({ ...autoPositionDialog, open: false })}>
            Cancel
          </Button>
          <Button onClick={handleAutoPosition} variant="contained">
            Auto Position
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default AssetPositioningInterface;