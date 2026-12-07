import {
  Edit as EditIcon
} from '@mui/icons-material';
import {
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Container,
  Divider,
  Grid,
  Paper,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { Supplier } from '../../../types/asset.types';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel = (props: TabPanelProps) => {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`supplier-tabpanel-${index}`}
      aria-labelledby={`supplier-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
};

const SupplierDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/suppliers'
  );
  
  const [supplier, setSupplier] = useState<Supplier | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
    const [tabValue, setTabValue] = useState<number>(0);

    useEffect(() => {
    if (id) {
      loadSupplier(id);
    }
  }, [id]);
  
  const loadSupplier = async (supplierId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getSupplierById(supplierId);
      setSupplier(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load supplier details');
      console.error('Error loading supplier:', err);
    }
  };
  
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  const handleEdit = () => {
    if (id) {
      toEdit(id);
    }
  };
  
  const handleBack = () => {
    backToListing();
  };
  
  if (loading) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }
  
  if (error || !supplier) {
    return (
      <Container maxWidth="lg">
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error || 'Supplier not found'}</Typography>
        </Paper>
        <Box sx={{ mt: 2 }}>
          <Button variant="outlined" onClick={handleBack}>
            Back to Suppliers
          </Button>
        </Box>
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: 4, mb: 4 }}>
        <Grid container spacing={3} alignItems="center" justifyContent="space-between">
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              {supplier.name}
            </Typography>
            {supplier.company && (
              <Chip 
                label={`Company: ${supplier.company.name}`} 
                color="primary" 
                variant="outlined"
              />
            )}
          </Grid>
          <Grid item>
            <Button
              variant="contained"
              color="primary"
              startIcon={<EditIcon />}
              onClick={handleEdit}
              sx={{ mr: 1 }}
            >
              Edit
            </Button>
          </Grid>
        </Grid>
      </Box>
      
      <Card sx={{ mb: 4 }}>
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange} aria-label="supplier tabs">
            <Tab label="Details" id="supplier-tab-0" aria-controls="supplier-tabpanel-0" />
            <Tab 
              label={`Asset Categories (${supplier.assetCategories?.length || 0})`} 
              id="supplier-tab-1" 
              aria-controls="supplier-tabpanel-1" 
            />
            <Tab 
              label={`Locations (${supplier.locations?.length || 0})`} 
              id="supplier-tab-2" 
              aria-controls="supplier-tabpanel-2" 
            />
            <Tab 
              label={`Transaction Types (${supplier.transactionTypes?.length || 0})`} 
              id="supplier-tab-3" 
              aria-controls="supplier-tabpanel-3" 
            />
          </Tabs>
        </Box>
        
        <TabPanel value={tabValue} index={0}>
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <Typography variant="h6" gutterBottom>
                Basic Information
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Company
                </Typography>
                <Typography variant="body1">
                  {supplier.company?.name || 'Not specified'}
                </Typography>
              </Box>
            </Grid>
            
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" gutterBottom>
                Additional Information
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Comments
                </Typography>
                <Typography variant="body1">
                  {supplier.comments || 'No comments'}
                </Typography>
              </Box>
            </Grid>
            
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" gutterBottom>
                Audit Information
              </Typography>
              <Grid container spacing={3}>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Created At
                    </Typography>
                    <Typography variant="body1">
                      {supplier.created_at ? new Date(supplier.created_at).toLocaleString() : 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Created By
                    </Typography>
                    <Typography variant="body1">
                      {supplier.created_by_detail?.name || 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Updated At
                    </Typography>
                    <Typography variant="body1">
                      {supplier.updated_at ? new Date(supplier.updated_at).toLocaleString() : 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Updated By
                    </Typography>
                    <Typography variant="body1">
                      {supplier.updated_by_detail?.name || 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
              </Grid>
            </Grid>
          </Grid>
        </TabPanel>
        
        <TabPanel value={tabValue} index={1}>
          {!supplier.assetCategories || supplier.assetCategories.length === 0 ? (
            <Typography>No asset categories associated with this supplier</Typography>
          ) : (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Category Name</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {supplier.assetCategories.map((category) => (
                    <TableRow key={category.id}>
                      <TableCell>{category.name}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </TabPanel>
        
        <TabPanel value={tabValue} index={2}>
          {!supplier.locations || supplier.locations.length === 0 ? (
            <Typography>No locations associated with this supplier</Typography>
          ) : (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Location Name</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {supplier.locations.map((location) => (
                    <TableRow key={location.id}>
                      <TableCell>{location.name}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </TabPanel>
        
        <TabPanel value={tabValue} index={3}>
          {!supplier.transactionTypes || supplier.transactionTypes.length === 0 ? (
            <Typography>No transaction types associated with this supplier</Typography>
          ) : (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Transaction Type</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {supplier.transactionTypes.map((type) => (
                    <TableRow key={type.id}>
                      <TableCell>{type.name}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </TabPanel>
      </Card>
      
      <Box sx={{ mt: 2, mb: 4 }}>
        <Button variant="outlined" onClick={handleBack}>
          Back to Suppliers
        </Button>
      </Box>
    </Container>
  );
};

export default SupplierDetail;