import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CircularProgress,
  Divider,
  Paper,
  Typography,
  Tab,
  Tabs,
  Link,
  Alert
} from '@mui/material';
import {
  Edit as EditIcon,
  ArrowBack as ArrowBackIcon
} from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { Manufacturer } from '../../../types/asset.types';
import Images from '@/assets/Images';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const ManufacturerDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/manufacturers'
  );
  
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [manufacturer, setManufacturer] = useState<Manufacturer | null>(null);
  const [tabValue, setTabValue] = useState<number>(0);
  
  useEffect(() => {
    if (id) {
      loadManufacturer(id);
    }
  }, [id]);
  
  const loadManufacturer = async (manufacturerId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getManufacturerById(manufacturerId);
      setManufacturer(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load manufacturer details');
      console.error('Error loading manufacturer:', err);
    }
  };
  
  const handleEdit = () => {
    if (id) {
      toEdit(id);
    }
  };

  const handleViewHistory = () => {
    if (id) {
      navigate(`/manufacturers/history/${id}`);
    }
  };

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <ArrowBackIcon sx={{ fontSize: 22 }} />
          </Link>
          Manufacturer View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  if (error || !manufacturer) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <ArrowBackIcon sx={{ fontSize: 22 }} />
          </Link>
          Manufacturer View
        </h3>
        <Alert severity="error">
          Error loading manufacturer details. Please try again later.
        </Alert>
      </div>
    );
  }

  // TabPanel component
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
        id={`manufacturer-tabpanel-${index}`}
        aria-labelledby={`manufacturer-tab-${index}`}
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

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        <Link onClick={() => backToListing()} className="back">
          {<img src={Images.BACK} alt="Back" width="22" /> }
        </Link>
        Manufacturer View
      </h3>
      
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton 
                  module="manufacturer"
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
          <div className="bordered r10" style={{ padding: '20px' }}>
            <Box sx={{ mt: 2, mb: 4 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
                <Box>
                  <Typography variant="h4" component="h1" gutterBottom>
                    {manufacturer?.name}
                  </Typography>
                </Box>
              </Box>
            </Box>
            
            {error && (
              <Paper sx={{ p: 3, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
                <Typography>{error}</Typography>
              </Paper>
            )}
            
            <Card sx={{ mb: 4 }}>
              <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
                <Tabs value={tabValue} onChange={handleTabChange} aria-label="manufacturer tabs">
                  <Tab label="Details" id="manufacturer-tab-0" aria-controls="manufacturer-tabpanel-0" />
                </Tabs>
              </Box>
              
              <TabPanel value={tabValue} index={0}>
                <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                  <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                    <Typography variant="h6" gutterBottom>
                      Basic Information
                    </Typography>
                    <Box sx={{ mb: 2 }}>
                      <Typography variant="subtitle2" color="text.secondary">
                        Name
                      </Typography>
                      <Typography variant="body1">
                        {manufacturer?.name}
                      </Typography>
                    </Box>
                    
                    {manufacturer?.description && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Description
                        </Typography>
                        <Typography variant="body1">
                          {manufacturer.description}
                        </Typography>
                      </Box>
                    )}
                    
                    {manufacturer?.website && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Website
                        </Typography>
                        <Typography variant="body1">
                          <a href={manufacturer.website} target="_blank" rel="noopener noreferrer">
                            {manufacturer.website}
                          </a>
                        </Typography>
                      </Box>
                    )}
                  </Box>
                  
                  <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                    <Typography variant="h6" gutterBottom>
                      Contact Information
                    </Typography>
                    
                    {manufacturer?.contact_email && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Email
                        </Typography>
                        <Typography variant="body1">
                          <a href={`mailto:${manufacturer.contact_email}`}>
                            {manufacturer.contact_email}
                          </a>
                        </Typography>
                      </Box>
                    )}
                    
                    {manufacturer?.contact_phone && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Phone
                        </Typography>
                        <Typography variant="body1">
                          {manufacturer.contact_phone}
                        </Typography>
                      </Box>
                    )}
                  </Box>
                  
                  <Box sx={{ width: '100%', mt: 2 }}>
                    <Divider sx={{ my: 2 }} />
                    <Typography variant="h6" gutterBottom>
                      Audit Information
                    </Typography>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created At
                          </Typography>
                          <Typography variant="body1">
                            {manufacturer?.created_at ? new Date(manufacturer.created_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created By
                          </Typography>
                          <Typography variant="body1">
                            {manufacturer?.created_by_detail?.name || manufacturer?.created_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated At
                          </Typography>
                          <Typography variant="body1">
                            {manufacturer?.updated_at ? new Date(manufacturer.updated_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated By
                          </Typography>
                          <Typography variant="body1">
                            {manufacturer?.updated_by_detail?.name || manufacturer?.updated_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                    </Box>
                  </Box>
                </Box>
              </TabPanel>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ManufacturerDetail;