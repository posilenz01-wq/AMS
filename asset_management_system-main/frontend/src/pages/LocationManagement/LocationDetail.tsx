import React from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Box, Link, CircularProgress, Alert, Typography } from '@mui/material';

import Images from '@/assets/Images';
import styles from './LocationDetail.module.scss';
import { useGetLocationByIdQuery } from '../../store/api/locationApi';
import { Location } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

import { PermissionButton } from '@/components/common/PermissionButton';
import CustomFieldsDisplay from '@/components/common/CustomFieldsDisplay';
import Button from '@/components/common/Button/Button';

const LocationDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { backToListing, toEdit } = useAutoPaginationNavigation(navigate, '/locations');
  
  const { data, isLoading } = useGetLocationByIdQuery(id || '', {
    skip: !id
  });

  const location = data as Location | undefined;

  const handleEdit = () => {
    toEdit(id || '');
  };

  // Navigate to view site history
  const handleViewHistory = () => {
    if (id) {
      navigate(`/locations/history/${id}`);
    }
  };

  const handleBackToListing = () => {
    backToListing();
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Location View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (!location) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Location View
        </h3>
        <Alert severity="error">Error loading location details. Please try again later.</Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBackToListing} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Location View
      </h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft"></div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton
                  module="location"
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
          <div className={`${styles.locationDetWrapper}`}>
            <div className={`${styles.locationDetContainer} bordered r10`}>
              <h4>{location.name}</h4>

              {/* Location hierarchy breadcrumb */}
              <Box sx={{ mb: 3 }}>
                <label className="label">Hierarchy Path:</label>
                <Typography>{location.location_hierarchy}</Typography>
              </Box>


              {/* Basic details */}
              <section className={`border_bottom ${styles.locationBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Location Name</label>
                    <h5 className="body1">{location.name}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Location Type</label>
                    <h5 className="body1">{location.location_type || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Site</label>
                    <h5 className="body1">{location.site_detail?.name || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Latitude</label>
                    <h5 className="body1">{location.latitude || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Longitude</label>
                    <h5 className="body1">{location.longitude || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Address</label>
                    <h5 className="body1">{location.address || '--'}</h5>
                  </div>
                </div>
              </section>

              {/* Parent / Child / Assets */}
              <section className='border_bottom pb_30 pt_30'>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Parent Location</label>
                    <h5 className="body1">{location.parent_location_detail?.name || 'None'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Child Locations</label>
                    <h5 className="body1">{location.child_count || 0}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Assets</label>
                    <h5 className="body1">{location.asset_count || 0}</h5>
                  </div>
                </div>
              </section>

              {location.description && (
                <section className='border_bottom pb_30 pt_30'>
                  <div className="d_flex wrap">
                    <div className="col_100 mt_10 mb_10">
                      <label className="label">Description</label>
                      <h5 className="body1">{location.description}</h5>
                    </div>
                  </div>
                </section>
              )}

              <CustomFieldsDisplay
                customFields={location.custom_fields_detail || {}}
                sectionClassName="border_bottom pb_30 pt_30"
                entityType='location'
              />

              <section className='pb_30 pt_30'>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {location.created_at ? new Date(location.created_at).toLocaleString() : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {location.created_by_detail?.name || location.created_by || 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {location.updated_at ? new Date(location.updated_at).toLocaleString() : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {location.updated_by_detail?.name || location.updated_by || 'Unknown'}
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

export default LocationDetail;
