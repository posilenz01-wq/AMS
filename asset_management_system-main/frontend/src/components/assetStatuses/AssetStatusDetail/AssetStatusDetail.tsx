import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Alert,
  Card,
  Divider,
  IconButton
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { Edit, ArrowBack } from '@mui/icons-material';
import assetStatusesService, { AssetStatuses } from '../../../services/assetStatusesService';
import Images from '@/assets/Images';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const AssetStatusDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Use the complete pagination navigation hook
  const { backToListing, toEdit } = useCompletePaginationNavigation(navigate, '/asset-statuses');
  
  const [assetStatus, setAssetStatus] = useState<AssetStatuses | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadAssetStatus(id);
    }
  }, [id]);

  // Navigate to view site history
  const handleViewHistory = () => {
    if (id) {
      navigate(`/asset-statuses/history/${id}`);
    }
  };

  const loadAssetStatus = async (statusId: string) => {
    try {
      setLoading(true);
      const data = await assetStatusesService.getAssetStatusesById(statusId);
      setAssetStatus(data);
      setError(null);
    } catch (err) {
      setError('Failed to load asset status details');
      console.error('Error loading asset status:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <IconButton 
            onClick={() => backToListing()} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Status View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  if (error) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <IconButton 
            onClick={() => backToListing()} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Status View
        </h3>
        <Alert severity="error">{error}</Alert>
      </div>
    );
  }

  if (!assetStatus) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <IconButton 
            onClick={() => backToListing()} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Status View
        </h3>
        <Alert severity="warning">Asset status not found</Alert>
      </div>
    );
  }

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        <IconButton 
          onClick={() => backToListing()} 
          className="back"
          aria-label="Go back"
          size="small"
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </IconButton>
        Asset Status View
      </h3>
      
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton
                  module="asset_status"
                  permissionAction="edit"
                  variant="contained"
                  color="primary"
                  onClick={() => toEdit(id!)}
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
        
        <div className="gridWrapper" style={{ padding: '20px' }}>
          <div className="bordered r10" style={{ padding: '20px' }}>
            <Box sx={{ mt: 2, mb: 4 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
                <Box>
                  <Typography variant="h4" component="h1" gutterBottom>
                    {assetStatus?.name}
                  </Typography>
                </Box>
              </Box>
            </Box>
            
            <Card sx={{ mb: 4 }}>
              <Box sx={{ p: 3 }}>
                <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                  <Box sx={{ display: 'flex', gap: 2, flexWrap: 'nowrap' }}>
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="subtitle2" color="text.secondary">
                        Name
                      </Typography>
                      <Typography variant="body1">
                        {assetStatus?.name}
                      </Typography>
                    </Box>

                    <Box sx={{ flex: 1 }}>
                      <Typography variant="subtitle2" color="text.secondary">
                        Include in Utilization
                      </Typography>
                      <Typography variant="body1">
                        {assetStatus?.include_in_utilization ? 'Yes' : 'No'}
                      </Typography>
                    </Box>
                    
                    {assetStatus?.description && (
                      <Box sx={{ flex: 1 }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Description
                        </Typography>
                        <Typography variant="body1">
                          {assetStatus.description}
                        </Typography>
                      </Box>
                    )}

                    <Box sx={{ flex: 1 }}></Box>
                  </Box>
                  
                  <Box sx={{ width: '100%', mt: 2 }}>
                    <Divider sx={{ my: 2 }} />
                    <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created At
                          </Typography>
                          <Typography variant="body1">
                            {assetStatus?.created_at ? new Date(assetStatus.created_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created By
                          </Typography>
                          <Typography variant="body1">
                            {assetStatus?.created_by_detail?.name || assetStatus?.created_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated At
                          </Typography>
                          <Typography variant="body1">
                            {assetStatus?.updated_at ? new Date(assetStatus.updated_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated By
                          </Typography>
                          <Typography variant="body1">
                            {assetStatus?.updated_by_detail?.name || assetStatus?.updated_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                    </Box>
                  </Box>

                </Box>
              </Box>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AssetStatusDetail;