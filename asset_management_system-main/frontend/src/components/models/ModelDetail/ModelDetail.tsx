import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CircularProgress,
  Divider,
  Paper,
  Typography,
  Chip,
  Tab,
  Tabs,
  Link,
  Alert
} from '@mui/material';
import {
  Edit as EditIcon,
} from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { Model, Manufacturer } from '../../../types/asset.types';
import Images from '@/assets/Images';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const ModelDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/models'
  );
  
  
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [model, setModel] = useState<Model | null>(null);
  const [manufacturer, setManufacturer] = useState<Manufacturer | null>(null);
  const [tabValue, setTabValue] = useState<number>(0);
  
  useEffect(() => {
    if (id) {
      loadModel(id);
    }
  }, [id]);
  
  const loadModel = async (modelId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getModelById(modelId);
      setModel(data);
      
      // Load manufacturer details if available
      if (data.manufacturer) {
        try {
          const manufacturerData = await assetService.getManufacturerById(data.manufacturer);
          setManufacturer(manufacturerData);
        } catch (err) {
          console.error('Error loading manufacturer:', err);
        }
      }
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load model details');
      console.error('Error loading model:', err);
    }
  };
  
  const handleEdit = () => {
    if (id) {
      toEdit(id);
    }
  };

  const handleViewHistory = () => {
    if (id) {
      navigate(`/models/history/${id}`);
    }
  };
  
  const handleViewManufacturer = () => {
    if (model?.manufacturer) {
      navigate(`/manufacturers/${model.manufacturer}`);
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
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Model View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  if (error || !model) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Model View
        </h3>
        <Alert severity="error">
          Error loading model details. Please try again later.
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
        id={`model-tabpanel-${index}`}
        aria-labelledby={`model-tab-${index}`}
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
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={() => backToListing()} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Model View
      </h3>
      
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton
                  module="model"
                  permissionAction="edit" 
                  variant="contained" 
                  color="primary" 
                  onClick={handleEdit}
                  className="button button__solid--primary"
                  startIcon={<EditIcon />}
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
            <Box sx={{ mb: 3 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <Box>
                  <Typography variant="h4" component="h1" gutterBottom>
                    {model?.name}
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                    {model?.code && (
                      <Chip
                        label={`Code: ${model.code}`}
                        color="default"
                        variant="outlined"
                      />
                    )}
                  </Box>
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
                <Tabs value={tabValue} onChange={handleTabChange} aria-label="model tabs">
                  <Tab label="Details" id="model-tab-0" aria-controls="model-tabpanel-0" />
                  <Tab label="Specifications" id="model-tab-1" aria-controls="model-tabpanel-1" />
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
                        {model?.name}
                      </Typography>
                    </Box>
                    
                    {model?.code && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Code
                        </Typography>
                        <Typography variant="body1">
                          {model.code}
                        </Typography>
                      </Box>
                    )}
                    
                    <Box sx={{ mb: 2 }}>
                      <Typography variant="subtitle2" color="text.secondary">
                        Manufacturer
                      </Typography>
                      <Typography variant="body1">
                        {manufacturer ? (
                          <Link 
                            href="#" 
                            onClick={(e) => {
                              e.preventDefault();
                              handleViewManufacturer();
                            }}
                          >
                            {manufacturer.name}
                          </Link>
                        ) : (
                          model?.manufacturer_name || 'Unknown'
                        )}
                      </Typography>
                    </Box>
                    
                    {model?.description && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Description
                        </Typography>
                        <Typography variant="body1">
                          {model.description}
                        </Typography>
                      </Box>
                    )}
                    {model?.notes && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Notes
                        </Typography>
                        <Typography variant="body1">
                          {model.notes}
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
                            {model?.created_at ? new Date(model.created_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated At
                          </Typography>
                          <Typography variant="body1">
                            {model?.updated_at ? new Date(model.updated_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created By
                          </Typography>
                          <Typography variant="body1">
                            {model?.created_by_detail?.name || model.created_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated By
                          </Typography>
                          <Typography variant="body1">
                            {model?.updated_by_detail?.name || model.updated_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                    </Box>
                  </Box>
                </Box>
              </TabPanel>
              
              <TabPanel value={tabValue} index={1}>
                <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                  <Box sx={{ width: '100%' }}>
                    <Typography variant="h6" gutterBottom>
                      Technical Specifications
                    </Typography>
                    
                    {model?.specifications && Object.keys(model.specifications).length > 0 ? (
                      Object.entries(model.specifications).map(([key, value]) => (
                        <Box key={key} sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            {key}
                          </Typography>
                          <Typography variant="body1">
                            {String(value)}
                          </Typography>
                        </Box>
                      ))
                    ) : (
                      <Typography variant="body1" color="text.secondary">
                        No specifications available
                      </Typography>
                    )}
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

export default ModelDetail;