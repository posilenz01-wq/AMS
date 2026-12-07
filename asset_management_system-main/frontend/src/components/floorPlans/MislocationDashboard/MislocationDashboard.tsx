import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Chip,
  Button,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Tabs,
  Tab,
  Badge,
  Tooltip,
  LinearProgress,
  CircularProgress,
  Switch,
  FormControlLabel,
} from '@mui/material';
import {
  Warning,
  CheckCircle,
  Error,
  Info,
  Refresh,
  FilterList,
  Visibility,
  Edit,
  Delete,
  Add,
  Analytics,
  LocationOn,
  Schedule,
  TrendingUp,
  TrendingDown,
  Settings,
} from '@mui/icons-material';
import { format, formatDistanceToNow } from 'date-fns';
import {
  AssetMislocationEvent,
  MislocationHighlightingRule,
  RFIDDetectionRule,
  MislocationAnalytics,
  MislocationEventFilters,
  MislocationResolutionInput,
} from '../../../types/floorPlanIntegration.types';
import floorPlanIntegrationService from '../../../services/floorPlanIntegrationService';
import toast from '../../../utils/toast';

interface MislocationDashboardProps {
  floorPlanId?: string;
  locationId?: string;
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

const SEVERITY_COLORS = {
  LOW: '#4CAF50',
  MEDIUM: '#FFC107',
  HIGH: '#FF9800',
  CRITICAL: '#F44336',
};

const SEVERITY_ICONS = {
  LOW: Info,
  MEDIUM: Warning,
  HIGH: Warning,
  CRITICAL: Error,
};

const MislocationDashboard: React.FC<MislocationDashboardProps> = ({
  floorPlanId,
  locationId,
}) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');
  const [tabValue, setTabValue] = useState(0);

  // Data state
  const [events, setEvents] = useState<AssetMislocationEvent[]>([]);
  const [analytics, setAnalytics] = useState<MislocationAnalytics | null>(null);
  const [highlightingRules, setHighlightingRules] = useState<MislocationHighlightingRule[]>([]);
  const [detectionRules, setDetectionRules] = useState<RFIDDetectionRule[]>([]);

  // Filter state
  const [filters, setFilters] = useState<MislocationEventFilters>({
    is_resolved: false,
    page: 1,
    limit: 20,
    ordering: '-detection_timestamp',
  });

  // Dialog state
  const [resolutionDialog, setResolutionDialog] = useState<{
    open: boolean;
    event?: AssetMislocationEvent;
  }>({ open: false });

  const [ruleDialog, setRuleDialog] = useState<{
    open: boolean;
    type: 'highlighting' | 'detection';
    rule?: MislocationHighlightingRule | RFIDDetectionRule;
  }>({ open: false, type: 'highlighting' });

  // Auto-refresh state
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState<NodeJS.Timeout | null>(null);

  useEffect(() => {
    loadData();
  }, [filters, floorPlanId, locationId]);

  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(loadData, 30000); // Refresh every 30 seconds
      setRefreshInterval(interval);
      return () => clearInterval(interval);
    } else if (refreshInterval) {
      clearInterval(refreshInterval);
      setRefreshInterval(null);
    }
  }, [autoRefresh]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError('');

      const eventFilters = { ...filters };
      if (locationId) {
        eventFilters.expected_location = locationId;
      }

      const [eventsResponse, analyticsData, highlightingRulesData, detectionRulesData] = await Promise.all([
        floorPlanIntegrationService.getMislocationEvents(eventFilters),
        floorPlanIntegrationService.getMislocationAnalytics(),
        floorPlanIntegrationService.getHighlightingRules(),
        floorPlanIntegrationService.getRFIDDetectionRules(),
      ]);

      setEvents(eventsResponse.results);
      setAnalytics(analyticsData);
      setHighlightingRules(highlightingRulesData);
      setDetectionRules(detectionRulesData);
    } catch (err) {
      console.error('Failed to load mislocation data:', err);
      setError('Failed to load mislocation data');
      toast.error('Failed to load mislocation data');
    } finally {
      setLoading(false);
    }
  };

  const handleResolveEvent = async (eventId: string, resolution: MislocationResolutionInput) => {
    try {
      await floorPlanIntegrationService.resolveMislocationEvent(eventId, resolution);
      toast.success('Mislocation event resolved successfully');
      loadData();
      setResolutionDialog({ open: false });
    } catch (error) {
      console.error('Failed to resolve event:', error);
      toast.error('Failed to resolve mislocation event');
    }
  };

  const handleBulkResolve = async (eventIds: string[], resolution: MislocationResolutionInput) => {
    try {
      const result = await floorPlanIntegrationService.bulkResolveMislocationEvents(eventIds, resolution);
      toast.success(`Resolved ${result.resolved} events successfully`);
      if (result.failed > 0) {
        toast.warning(`Failed to resolve ${result.failed} events`);
      }
      loadData();
    } catch (error) {
      console.error('Failed to bulk resolve events:', error);
      toast.error('Failed to bulk resolve events');
    }
  };

  const getSeverityIcon = (severity: string) => {
    const IconComponent = SEVERITY_ICONS[severity as keyof typeof SEVERITY_ICONS] || Info;
    return <IconComponent style={{ color: SEVERITY_COLORS[severity as keyof typeof SEVERITY_COLORS] }} />;
  };

  const renderAnalyticsCards = () => {
    if (!analytics) return null;

    return (
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Total Events
                  </Typography>
                  <Typography variant="h4">
                    {analytics.total_events}
                  </Typography>
                </Box>
                <Warning color="action" />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Pending
                  </Typography>
                  <Typography variant="h4" color="error">
                    {analytics.pending_events}
                  </Typography>
                </Box>
                <Error color="error" />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Resolved
                  </Typography>
                  <Typography variant="h4" color="success.main">
                    {analytics.resolved_events}
                  </Typography>
                </Box>
                <CheckCircle color="success" />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Resolution Rate
                  </Typography>
                  <Typography variant="h4">
                    {analytics.total_events > 0 
                      ? Math.round((analytics.resolved_events / analytics.total_events) * 100)
                      : 0}%
                  </Typography>
                </Box>
                <TrendingUp color="primary" />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    );
  };

  const renderEventsTable = () => (
    <TableContainer component={Paper}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>Asset</TableCell>
            <TableCell>Expected Location</TableCell>
            <TableCell>Detected Location</TableCell>
            <TableCell>Severity</TableCell>
            <TableCell>Detection Time</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Actions</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {events.map((event) => (
            <TableRow key={event.id}>
              <TableCell>
                <Box>
                  <Typography variant="body2" fontWeight="bold">
                    {event.asset_details?.name || event.asset}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {event.asset_details?.asset_tag}
                  </Typography>
                </Box>
              </TableCell>
              <TableCell>
                <Box display="flex" alignItems="center" gap={1}>
                  <LocationOn fontSize="small" color="action" />
                  <Typography variant="body2">
                    {event.expected_location_details?.name || event.expected_location}
                  </Typography>
                </Box>
              </TableCell>
              <TableCell>
                <Box display="flex" alignItems="center" gap={1}>
                  <LocationOn fontSize="small" color="error" />
                  <Typography variant="body2">
                    {event.detected_location_details?.name || event.detected_location}
                  </Typography>
                </Box>
              </TableCell>
              <TableCell>
                <Chip
                  icon={getSeverityIcon(event.severity_level)}
                  label={event.severity_level}
                  size="small"
                  style={{
                    backgroundColor: `${SEVERITY_COLORS[event.severity_level]}20`,
                    color: SEVERITY_COLORS[event.severity_level],
                  }}
                />
              </TableCell>
              <TableCell>
                <Box>
                  <Typography variant="body2">
                    {format(new Date(event.detection_timestamp), 'MMM dd, HH:mm')}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {formatDistanceToNow(new Date(event.detection_timestamp), { addSuffix: true })}
                  </Typography>
                </Box>
              </TableCell>
              <TableCell>
                <Chip
                  label={event.is_resolved ? 'Resolved' : 'Pending'}
                  color={event.is_resolved ? 'success' : 'error'}
                  size="small"
                />
              </TableCell>
              <TableCell>
                <Box display="flex" gap={1}>
                  <Tooltip title="View Details">
                    <IconButton size="small">
                      <Visibility />
                    </IconButton>
                  </Tooltip>
                  {!event.is_resolved && (
                    <Tooltip title="Resolve">
                      <IconButton
                        size="small"
                        onClick={() => setResolutionDialog({ open: true, event })}
                      >
                        <CheckCircle />
                      </IconButton>
                    </Tooltip>
                  )}
                </Box>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );

  const renderRulesTable = (type: 'highlighting' | 'detection') => {
    const rules = type === 'highlighting' ? highlightingRules : detectionRules;
    
    return (
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Description</TableCell>
              {type === 'highlighting' && <TableCell>Severity</TableCell>}
              {type === 'detection' && <TableCell>Type</TableCell>}
              <TableCell>Status</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rules.map((rule) => (
              <TableRow key={rule.id}>
                <TableCell>
                  <Typography variant="body2" fontWeight="bold">
                    {rule.name}
                  </Typography>
                </TableCell>
                <TableCell>
                  <Typography variant="body2">
                    {rule.description}
                  </Typography>
                </TableCell>
                {type === 'highlighting' && (
                  <TableCell>
                    <Chip
                      label={(rule as MislocationHighlightingRule).severity_level}
                      size="small"
                      style={{
                        backgroundColor: `${SEVERITY_COLORS[(rule as MislocationHighlightingRule).severity_level]}20`,
                        color: SEVERITY_COLORS[(rule as MislocationHighlightingRule).severity_level],
                      }}
                    />
                  </TableCell>
                )}
                {type === 'detection' && (
                  <TableCell>
                    <Chip
                      label={(rule as RFIDDetectionRule).rule_type}
                      size="small"
                      variant="outlined"
                    />
                  </TableCell>
                )}
                <TableCell>
                  <Chip
                    label={rule.is_active ? 'Active' : 'Inactive'}
                    color={rule.is_active ? 'success' : 'default'}
                    size="small"
                  />
                </TableCell>
                <TableCell>
                  <Box display="flex" gap={1}>
                    <Tooltip title="Edit">
                      <IconButton
                        size="small"
                        onClick={() => setRuleDialog({ open: true, type, rule })}
                      >
                        <Edit />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete">
                      <IconButton size="small" color="error">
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
  };

  if (loading && !events.length) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height="400px">
        <CircularProgress />
        <Typography variant="body2" sx={{ ml: 2 }}>
          Loading mislocation dashboard...
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          Mislocation Dashboard
        </Typography>
        <Box display="flex" gap={2} alignItems="center">
          <FormControlLabel
            control={
              <Switch
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
              />
            }
            label="Auto Refresh"
          />
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={loadData}
            disabled={loading}
          >
            Refresh
          </Button>
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={() => setRuleDialog({ open: true, type: 'detection' })}
          >
            Add Rule
          </Button>
        </Box>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Analytics Cards */}
      {renderAnalyticsCards()}

      {/* Tabs */}
      <Paper sx={{ mb: 3 }}>
        <Tabs
          value={tabValue}
          onChange={(_, newValue) => setTabValue(newValue)}
          indicatorColor="primary"
          textColor="primary"
        >
          <Tab
            label={
              <Badge badgeContent={analytics?.pending_events || 0} color="error">
                Events
              </Badge>
            }
          />
          <Tab label="Analytics" />
          <Tab label="Highlighting Rules" />
          <Tab label="Detection Rules" />
        </Tabs>

        <TabPanel value={tabValue} index={0}>
          {loading && <LinearProgress />}
          {renderEventsTable()}
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          <Typography variant="h6" gutterBottom>
            Mislocation Analytics
          </Typography>
          {/* Add charts and analytics here */}
        </TabPanel>

        <TabPanel value={tabValue} index={2}>
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
            <Typography variant="h6">
              Highlighting Rules ({highlightingRules.length})
            </Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setRuleDialog({ open: true, type: 'highlighting' })}
            >
              Add Rule
            </Button>
          </Box>
          {renderRulesTable('highlighting')}
        </TabPanel>

        <TabPanel value={tabValue} index={3}>
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
            <Typography variant="h6">
              Detection Rules ({detectionRules.length})
            </Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setRuleDialog({ open: true, type: 'detection' })}
            >
              Add Rule
            </Button>
          </Box>
          {renderRulesTable('detection')}
        </TabPanel>
      </Paper>

      {/* Resolution Dialog */}
      <Dialog
        open={resolutionDialog.open}
        onClose={() => setResolutionDialog({ open: false })}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Resolve Mislocation Event</DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
            <TextField
              label="Resolution Notes"
              multiline
              rows={4}
              fullWidth
              placeholder="Describe how this mislocation was resolved..."
            />
            <FormControlLabel
              control={<Switch />}
              label="Update asset location to detected location"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setResolutionDialog({ open: false })}>
            Cancel
          </Button>
          <Button
            onClick={() => {
              if (resolutionDialog.event) {
                handleResolveEvent(resolutionDialog.event.id, {
                  resolution_notes: 'Manual resolution', // Get from form
                  update_asset_location: false, // Get from form
                });
              }
            }}
            variant="contained"
          >
            Resolve
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default MislocationDashboard;