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
import { Edit, ArrowBack } from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import assetConditionService, { AssetCondition } from '../../../services/assetConditionService';
import Images from '@/assets/Images';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const AssetConditionDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/asset-conditions'
  );
  
  const [condition, setCondition] = useState<AssetCondition | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadAssetCondition(id);
    }
  }, [id]);

  const loadAssetCondition = async (conditionId: string) => {
    try {
      setLoading(true);
      const data = await assetConditionService.getAssetConditionById(conditionId);
      setCondition(data);
      setError(null);
    } catch (err) {
      setError('Failed to load asset condition details');
      console.error('Error loading asset condition:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = () => {
    if (id) {
      toEdit(id);
    }
  };

  const handleViewHistory = () => {
    if (id) {
      navigate(`/asset-conditions/history/${id}`);
    }
  };

  const handleBack = () => {
    backToListing();
  };

  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <IconButton 
            onClick={handleBack} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Condition View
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
            onClick={handleBack} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Condition View
        </h3>
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      </div>
    );
  }

  if (!condition) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <IconButton 
            onClick={handleBack} 
            className="back"
            aria-label="Go back"
            size="small"
          >
            <ArrowBack sx={{ fontSize: 22 }} />
          </IconButton>
          Asset Condition View
        </h3>
        <Alert severity="warning" sx={{ mb: 2 }}>
          Asset condition not found
        </Alert>
      </div>
    );
  }

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        <IconButton 
          onClick={handleBack} 
          className="back"
          aria-label="Go back"
          size="small"
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </IconButton>
        Asset Condition View
      </h3>
      
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton 
                  module="asset_condition"
                  permissionAction="edit"
                  variant="contained" 
                  color="primary" 
                  onClick={handleEdit}
                  className="button button__solid--primary"
                  startIcon={<Edit />}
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
        
        <div className="gridWrapper" style={{padding: '20px'}}>
          <div className="bordered r10 p20" style={{ padding: '20px' }}>
            <Box sx={{ mt: 2, mb: 4 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
                <Box>
                  <Typography variant="h4" component="h1" gutterBottom>
                    {condition?.name}
                  </Typography>
                </Box>
              </Box>
            </Box>
            
            <Card sx={{ mb: 4 }}>
              <Box sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                  <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                      <Box sx={{ flex: '1 1 calc(33.333% - 16px)', minWidth: '200px' }}>
                        <Typography variant="subtitle2" color="text.secondary">
                          Name
                        </Typography>
                        <Typography variant="body1">
                          {condition?.name}
                        </Typography>
                      </Box>
                      
                      {condition?.description && (
                        <Box sx={{ flex: '1 1 calc(33.333% - 16px)', minWidth: '200px' }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Description
                          </Typography>
                          <Typography variant="body1">
                            {condition.description}
                          </Typography>
                        </Box>
                      )}
                    </Box>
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
                            {condition?.created_at ? new Date(condition.created_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Created By
                          </Typography>
                          <Typography variant="body1">
                            {condition?.created_by_detail?.name || condition?.created_by || 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px', pr: 2 }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated At
                          </Typography>
                          <Typography variant="body1">
                            {condition?.updated_at ? new Date(condition.updated_at).toLocaleString() : 'Unknown'}
                          </Typography>
                        </Box>
                      </Box>
                      <Box sx={{ flex: '1 1 50%', minWidth: '300px' }}>
                        <Box sx={{ mb: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Updated By
                          </Typography>
                          <Typography variant="body1">
                            {condition?.updated_by_detail?.name || condition?.updated_by || 'Unknown'}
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

export default AssetConditionDetail;