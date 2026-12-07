import React from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Box, Link, CircularProgress, Alert } from '@mui/material';
import Images from '@/assets/Images';
import styles from './SiteDetail.module.scss';
import { useGetSiteByIdQuery } from '../../store/api/siteApi';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const SiteDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { backToListing, toEdit } = useAutoPaginationNavigation(navigate, '/sites');
  
  const { 
    data: site, 
    isLoading, 
    error,
    isFetching,
  } = useGetSiteByIdQuery(id || '');
  
  const handleEdit = () => {
    toEdit(id || '');
  };

  // Navigate to view site history
  const handleViewHistory = () => {
    if (id) {
      navigate(`/sites/history/${id}`);
    }
  };

  const handleBackToListing = () => {
    backToListing();
  };

  // Loading state
  if (isFetching || isLoading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Site View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  // Error state
  if (error || !site) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Site View
        </h3>
        <Alert severity="error">
          Error loading site details. Please try again later.
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBackToListing} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Site View
      </h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton 
                  module="site"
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
          <div className={`${styles.siteDetWrapper}`}>
            <div className={`${styles.siteDetContainer} bordered r10`}>
              <h4>{site.name}</h4>
              <section className={`border_bottom ${styles.siteBasic}`}>
                <div className="d_flex">
                  <div className="col_33">
                    <label className="label">Site Name</label>
                    <h5 className="body1">{site.name}</h5>
                  </div>
                  <div className="col_33">
                    <label className="label">Number of Locations</label>
                    <h5 className="body1">{site.location_count || 0}</h5>
                  </div>
                </div>
              </section>

              <section className='border_bottom pb_30 pt_30'>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Address Line 1</label>
                    <h5 className="body1">{site.address_line1}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Address Line 2</label>
                    <h5 className="body1">{site.address_line2 || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">City</label>
                    <h5 className="body1">{site.city}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">State</label>
                    <h5 className="body1">{site.state_detail?.name || site.state}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Country</label>
                    <h5 className="body1">{site.country_detail?.name || site.country}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Zip Code</label>
                    <h5 className="body1">{site.zip_code}</h5>
                  </div>
                </div>
              </section>

              <section className='border_bottom pb_30 pt_30'>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">{site.created_at ? new Date(site.created_at).toLocaleString() : 'Unknown'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">{site.created_by_detail?.name || site.created_by || 'Unknown'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">{site.updated_at ? new Date(site.updated_at).toLocaleString() : 'Unknown'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">{site.updated_by_detail?.name || site.updated_by || 'Unknown'}</h5>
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

export default SiteDetail;