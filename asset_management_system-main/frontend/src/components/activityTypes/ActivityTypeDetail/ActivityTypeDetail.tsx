import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  CircularProgress,
  Alert,
  Link,
} from '@mui/material';
import { ActivityType } from '../../../types/asset.types';
import scheduleService from '../../../services/scheduleService';
import Images from '@/assets/Images';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

const ActivityTypeDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation for return to listing
  const { backToListing } = useAutoPaginationNavigation(navigate, '/activity-types');
  
  const [activityType, setActivityType] = useState<ActivityType | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (id) {
      loadActivityType(id);
    }
  }, [id]);
  
  const loadActivityType = async (activityTypeId: string) => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await scheduleService.getActivityTypeById(activityTypeId);
      setActivityType(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load activity type details');
      console.error('Error loading activity type:', err);
    } finally {
      setLoading(false);
    }
  };
  
  const handleBack = () => {
    backToListing();
  };
  
  // Loading state
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Activity Type View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  // Error state
  if (error || !activityType) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Activity Type View
        </h3>
        <Alert severity="error">
          {error || 'Activity type not found. The activity type may not exist or you may not have permission to view it.'}
        </Alert>
      </div>
    );
  }
  
  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBack} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Activity Type View
      </h3>

      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.assetDetWrapper}`}>
            <div className={`${styles.assetDetContainer} bordered r10`}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <h4>
                  {activityType.name}
                </h4>
              </div>

              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Activity Type Name</label>
                    <h5 className="body1">
                      {activityType.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">
                      {activityType.description || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {activityType.created_by_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {activityType.created_at ? new Date(activityType.created_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Requirements
                </h4>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Payment Required</label>
                    <h5 className="body1">
                      {activityType.payment_required ? 'Yes' : 'No'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Checklist Required</label>
                    <h5 className="body1">
                      {activityType.checklist_required ? 'Yes' : 'No'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">File Upload Required</label>
                    <h5 className="body1">
                      {activityType.file_upload_required ? 'Yes' : 'No'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="pb_30 pt_30">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Audit Information
                </h4>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {activityType.updated_by_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {activityType.updated_at ? new Date(activityType.updated_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                </div>
              </section>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ActivityTypeDetail;