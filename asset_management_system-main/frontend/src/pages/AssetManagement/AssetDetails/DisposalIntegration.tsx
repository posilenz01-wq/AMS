import React, { useState, useEffect } from 'react';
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
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
  Alert,
  CircularProgress,
  Divider,
  Stepper,
  Step,
  StepLabel,
  StepContent,
} from '@mui/material';
import {
  Calculate as CalculateIcon,
  Preview as PreviewIcon,
  AccountBalance as AccountBalanceIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { format } from 'date-fns';
import {
  useCalculateDisposalAccumulatedDepreciationQuery,
  useCalculateDisposalGainLossQuery,
  usePreviewDisposalFinancialEntriesQuery,
  useGenerateDisposalFinancialEntriesMutation,
  useCalculatePartialDisposalQuery,
  useProcessPartialDisposalMutation,
} from '@/store/api/depreciationApi';
import { Asset } from '@/store/api/assetApi';
import { formatCurrency } from '@/utils/formatters';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
interface DisposalIntegrationProps {
  asset: Asset;
}

interface DisposalFormData {
  disposalDate: Date | null;
  disposalValue: number;
  disposalType: 'full' | 'partial';
  disposalPercentage?: number;
  disposalReason: string;
  disposalMethod: string;
  buyerInformation?: string;
  notes?: string;
}

const DisposalIntegration: React.FC<DisposalIntegrationProps> = ({ asset }) => {
  const [activeStep, setActiveStep] = useState(0);
  const [disposalData, setDisposalData] = useState<DisposalFormData>({
    disposalDate: new Date(),
    disposalValue: 0,
    disposalType: 'full',
    disposalReason: '',
    disposalMethod: 'sale',
    notes: '',
  });
  const [previewDialogOpen, setPreviewDialogOpen] = useState(false);
  const [confirmDialogOpen, setConfirmDialogOpen] = useState(false);
  const [calculationResults, setCalculationResults] = useState<any>(null);

  // API Hooks
  const {
    data: accumulatedDepreciation,
    isLoading: accDepLoading,
    refetch: refetchAccDep,
  } = useCalculateDisposalAccumulatedDepreciationQuery(
    {
      assetId: asset.id,
      disposalDate: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
    },
    { skip: !disposalData.disposalDate }
  );

  const {
    data: gainLoss,
    isLoading: gainLossLoading,
    refetch: refetchGainLoss,
  } = useCalculateDisposalGainLossQuery(
    {
      assetId: asset.id,
      disposalDate: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
      disposalValue: disposalData.disposalValue,
    },
    { skip: !disposalData.disposalDate || !disposalData.disposalValue }
  );

  const {
    data: financialEntries,
    isLoading: entriesLoading,
  } = usePreviewDisposalFinancialEntriesQuery(
    {
      assetId: asset.id,
      disposalDate: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
      disposalValue: disposalData.disposalValue,
    },
    { skip: !disposalData.disposalDate || !disposalData.disposalValue }
  );

  const {
    data: partialDisposalCalc,
    isLoading: partialCalcLoading,
  } = useCalculatePartialDisposalQuery(
    {
      assetId: asset.id,
      disposalPercentage: disposalData.disposalPercentage || 0,
      disposalDate: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
    },
    { skip: disposalData.disposalType !== 'partial' || !disposalData.disposalDate || !disposalData.disposalPercentage }
  );

  const [generateFinancialEntries] = useGenerateDisposalFinancialEntriesMutation();
  const [processPartialDisposal] = useProcessPartialDisposalMutation();

  useEffect(() => {
    if (accumulatedDepreciation && gainLoss) {
      setCalculationResults({
        accumulatedDepreciation: accumulatedDepreciation.accumulated_depreciation,
        gainLoss: gainLoss.gain_loss,
        netBookValue: parseFloat(asset.purchase_value) - accumulatedDepreciation.accumulated_depreciation,
      });
    }
  }, [accumulatedDepreciation, gainLoss, asset.purchase_value]);

  const handleNext = () => {
    setActiveStep((prevActiveStep) => prevActiveStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevActiveStep) => prevActiveStep - 1);
  };

  const handlePreviewDisposal = () => {
    setPreviewDialogOpen(true);
  };

  const handleConfirmDisposal = async () => {
    try {
      if (disposalData.disposalType === 'partial') {
        await processPartialDisposal({
          assetId: asset.id,
          disposalData: {
            disposal_date: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
            disposal_value: disposalData.disposalValue,
            disposal_percentage: disposalData.disposalPercentage,
            disposal_reason: disposalData.disposalReason,
            disposal_method: disposalData.disposalMethod,
            buyer_information: disposalData.buyerInformation,
            notes: disposalData.notes,
          },
        }).unwrap();
      } else {
        await generateFinancialEntries({
          assetId: asset.id,
          disposalData: {
            disposal_date: disposalData.disposalDate ? format(disposalData.disposalDate, 'yyyy-MM-dd') : '',
            disposal_value: disposalData.disposalValue,
            disposal_reason: disposalData.disposalReason,
            disposal_method: disposalData.disposalMethod,
            buyer_information: disposalData.buyerInformation,
            notes: disposalData.notes,
          },
        }).unwrap();
      }
      setConfirmDialogOpen(false);
      setPreviewDialogOpen(false);
    } catch (error) {
      console.error('Failed to process disposal:', error);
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

  const steps = [
    'Disposal Information',
    'Financial Calculations',
    'Review & Confirm',
  ];

  const getStepContent = (step: number) => {
    switch (step) {
      case 0:
        return (
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <DatePicker
                label="Disposal Date"
                value={disposalData.disposalDate}
                onChange={(newValue) => {
                  if (newValue && !isNaN(newValue.getTime())) {
                    setDisposalData({
                      ...disposalData,
                      disposalDate: newValue,
                    });
                  } else {
                    setDisposalData({
                      ...disposalData,
                      disposalDate: null,
                    });
                  }
                }}
                slotProps={{ 
                  textField: { fullWidth: true, required: true },
                  actionBar: {
                    actions: ['clear'],
                  },
                 }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Disposal Value"
                type="number"
                value={disposalData.disposalValue}
                onChange={(e) =>
                  setDisposalData({ ...disposalData, disposalValue: parseFloat(e.target.value) || 0 })
                }
                inputProps={{ min: 0, step: 0.01 }}
                required
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <FormControl fullWidth required>
                <InputLabel>Disposal Type</InputLabel>
                <Select
                  value={disposalData.disposalType}
                  label="Disposal Type"
                  onChange={(e) =>
                    setDisposalData({ ...disposalData, disposalType: e.target.value as 'full' | 'partial' })
                  }
                >
                  <MenuItem value="full">Full Disposal</MenuItem>
                  <MenuItem value="partial">Partial Disposal</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            {disposalData.disposalType === 'partial' && (
              <Grid item xs={12} md={6}>
                <TextField
                  fullWidth
                  label="Disposal Percentage"
                  type="number"
                  value={disposalData.disposalPercentage || ''}
                  onChange={(e) =>
                    setDisposalData({ ...disposalData, disposalPercentage: parseFloat(e.target.value) || 0 })
                  }
                  inputProps={{ min: 0, max: 100, step: 0.01 }}
                  required
                />
              </Grid>
            )}
            <Grid item xs={12} md={6}>
              <FormControl fullWidth required>
                <InputLabel>Disposal Method</InputLabel>
                <Select
                  value={disposalData.disposalMethod}
                  label="Disposal Method"
                  onChange={(e) =>
                    setDisposalData({ ...disposalData, disposalMethod: e.target.value })
                  }
                >
                  <MenuItem value="sale">Sale</MenuItem>
                  <MenuItem value="trade-in">Trade-in</MenuItem>
                  <MenuItem value="scrap">Scrap</MenuItem>
                  <MenuItem value="donation">Donation</MenuItem>
                  <MenuItem value="write-off">Write-off</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Disposal Reason"
                value={disposalData.disposalReason}
                onChange={(e) =>
                  setDisposalData({ ...disposalData, disposalReason: e.target.value })
                }
                required
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Buyer Information"
                value={disposalData.buyerInformation || ''}
                onChange={(e) =>
                  setDisposalData({ ...disposalData, buyerInformation: e.target.value })
                }
                multiline
                rows={2}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Notes"
                value={disposalData.notes || ''}
                onChange={(e) =>
                  setDisposalData({ ...disposalData, notes: e.target.value })
                }
                multiline
                rows={3}
              />
            </Grid>
          </Grid>
        );

      case 1:
        return (
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Alert severity="info" sx={{ mb: 2 }}>
                Financial calculations based on the disposal information provided.
              </Alert>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Original Cost
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(parseFloat(asset.purchase_value) || 0)}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Accumulated Depreciation
                  </Typography>
                  <Typography variant="h5">
                    {accDepLoading ? (
                      <CircularProgress size={20} />
                    ) : (
                      formatCurrency(accumulatedDepreciation?.accumulated_depreciation || 0)
                    )}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Net Book Value
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(calculationResults?.netBookValue || 0)}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Disposal Value
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(disposalData.disposalValue)}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Gain/Loss on Disposal
                  </Typography>
                  <Typography variant="h5" color={calculationResults?.gainLoss >= 0 ? 'success.main' : 'error.main'}>
                    {gainLossLoading ? (
                      <CircularProgress size={20} />
                    ) : (
                      formatCurrency(calculationResults?.gainLoss || 0)
                    )}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            {disposalData.disposalType === 'partial' && partialDisposalCalc && (
              <Grid item xs={12}>
                <Card>
                  <CardHeader title="Partial Disposal Impact" />
                  <CardContent>
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={3}>
                        <Typography variant="body2" color="textSecondary">
                          Disposal Percentage
                        </Typography>
                        <Typography variant="h6">
                          {disposalData.disposalPercentage}%
                        </Typography>
                      </Grid>
                      <Grid item xs={12} md={3}>
                        <Typography variant="body2" color="textSecondary">
                          Remaining Asset Value
                        </Typography>
                        <Typography variant="h6">
                          {formatCurrency(partialDisposalCalc.remaining_asset_value || 0)}
                        </Typography>
                      </Grid>
                      <Grid item xs={12} md={3}>
                        <Typography variant="body2" color="textSecondary">
                          Disposed Asset Value
                        </Typography>
                        <Typography variant="h6">
                          {formatCurrency(partialDisposalCalc.disposed_asset_value || 0)}
                        </Typography>
                      </Grid>
                      <Grid item xs={12} md={3}>
                        <Typography variant="body2" color="textSecondary">
                          New NBV
                        </Typography>
                        <Typography variant="h6">
                          {formatCurrency(partialDisposalCalc.new_nbv || 0)}
                        </Typography>
                      </Grid>
                    </Grid>
                  </CardContent>
                </Card>
              </Grid>
            )}
          </Grid>
        );

      case 2:
        return (
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Alert severity="warning" sx={{ mb: 2 }}>
                Please review all information before confirming the disposal. This action cannot be undone.
              </Alert>
            </Grid>
            <Grid item xs={12} md={6}>
              <Card>
                <CardHeader title="Disposal Summary" />
                <CardContent>
                  <Grid container spacing={2}>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Asset
                      </Typography>
                      <Typography variant="body1">
                        {asset.asset_tag} - {asset.asset_name}
                      </Typography>
                    </Grid>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Disposal Date
                      </Typography>
                      <Typography variant="body1">
                        {disposalData.disposalDate ? format(disposalData.disposalDate, 'MMM dd, yyyy') : '--'}
                      </Typography>
                    </Grid>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Disposal Type
                      </Typography>
                      <Typography variant="body1">
                        {disposalData.disposalType === 'full' ? 'Full Disposal' : 'Partial Disposal'}
                        {disposalData.disposalType === 'partial' && ` (${disposalData.disposalPercentage}%)`}
                      </Typography>
                    </Grid>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Disposal Value
                      </Typography>
                      <Typography variant="body1">
                        {formatCurrency(disposalData.disposalValue)}
                      </Typography>
                    </Grid>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Method
                      </Typography>
                      <Typography variant="body1">
                        {disposalData.disposalMethod}
                      </Typography>
                    </Grid>
                    <Grid item xs={6}>
                      <Typography variant="body2" color="textSecondary">
                        Reason
                      </Typography>
                      <Typography variant="body1">
                        {disposalData.disposalReason}
                      </Typography>
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6}>
              <Card>
                <CardHeader title="Financial Impact" />
                <CardContent>
                  <Grid container spacing={2}>
                    <Grid item xs={12}>
                      <Typography variant="body2" color="textSecondary">
                        Gain/Loss on Disposal
                      </Typography>
                      <Typography variant="h6" color={calculationResults?.gainLoss >= 0 ? 'success.main' : 'error.main'}>
                        {formatCurrency(calculationResults?.gainLoss || 0)}
                      </Typography>
                    </Grid>
                    <Grid item xs={12}>
                      <Typography variant="body2" color="textSecondary">
                        Net Book Value at Disposal
                      </Typography>
                      <Typography variant="h6">
                        {formatCurrency(calculationResults?.netBookValue || 0)}
                      </Typography>
                    </Grid>
                    <Grid item xs={12}>
                      <Typography variant="body2" color="textSecondary">
                        Accumulated Depreciation
                      </Typography>
                      <Typography variant="h6">
                        {formatCurrency(calculationResults?.accumulatedDepreciation || 0)}
                      </Typography>
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
            {financialEntries && (
              <Grid item xs={12}>
                <Card>
                  <CardHeader title="Financial Entries Preview" />
                  <CardContent>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Account</TableCell>
                            <TableCell>Description</TableCell>
                            <TableCell align="right">Debit</TableCell>
                            <TableCell align="right">Credit</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {financialEntries.map((entry: any, index: number) => (
                            <TableRow key={index}>
                              <TableCell>{entry.account}</TableCell>
                              <TableCell>{entry.description}</TableCell>
                              <TableCell align="right">
                                {entry.debit ? formatCurrency(entry.debit) : '--'}
                              </TableCell>
                              <TableCell align="right">
                                {entry.credit ? formatCurrency(entry.credit) : '--'}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </CardContent>
                </Card>
              </Grid>
            )}
          </Grid>
        );

      default:
        return 'Unknown step';
    }
  };

  return (
    <Box>
      <Card>
        <CardHeader
          title="Asset Disposal Integration"
          subheader="Process asset disposal with automatic financial entry generation"
        />
        <CardContent>
          <Stepper activeStep={activeStep} orientation="vertical">
            {steps.map((label, index) => (
              <Step key={label}>
                <StepLabel>{label}</StepLabel>
                <StepContent>
                  <Box sx={{ mb: 2 }}>
                    {getStepContent(index)}
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <div>
                      <Button
                        variant="contained"
                        onClick={index === steps.length - 1 ? handlePreviewDisposal : handleNext}
                        sx={{ mt: 1, mr: 1 }}
                      >
                        {index === steps.length - 1 ? 'Preview Disposal' : 'Continue'}
                      </Button>
                      <Button
                        disabled={index === 0}
                        onClick={handleBack}
                        sx={{ mt: 1, mr: 1 }}
                      >
                        Back
                      </Button>
                    </div>
                  </Box>
                </StepContent>
              </Step>
            ))}
          </Stepper>
        </CardContent>
      </Card>

      {/* Preview Dialog */}
      <Dialog open={previewDialogOpen} onClose={() => setPreviewDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Confirm Asset Disposal</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will permanently dispose of the asset and generate financial entries. This action cannot be undone.
          </Alert>
          <Typography variant="h6" gutterBottom>
            Disposal Summary
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={6}>
              <Typography variant="body2" color="textSecondary">Asset:</Typography>
              <Typography variant="body1">{asset.asset_tag} - {asset.asset_name}</Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="textSecondary">Disposal Value:</Typography>
              <Typography variant="body1">{formatCurrency(disposalData.disposalValue)}</Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="textSecondary">Gain/Loss:</Typography>
              <Typography variant="body1" color={calculationResults?.gainLoss >= 0 ? 'success.main' : 'error.main'}>
                {formatCurrency(calculationResults?.gainLoss || 0)}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="textSecondary">Disposal Date:</Typography>
              <Typography variant="body1">
                {disposalData.disposalDate ? format(disposalData.disposalDate, 'MMM dd, yyyy') : '--'}
              </Typography>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreviewDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleConfirmDisposal} variant="contained" color="primary">
            Confirm Disposal
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default DisposalIntegration;