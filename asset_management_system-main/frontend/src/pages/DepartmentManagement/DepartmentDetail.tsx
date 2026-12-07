import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Box, Link, CircularProgress, Alert } from '@mui/material';
import Images from '@/assets/Images';
import styles from './DepartmentDetail.module.scss';
import { Department } from '../../types/asset.types';
import assetService from '../../services/assetService';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const DepartmentDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { backToListing, toEdit } = useAutoPaginationNavigation(navigate, '/departments');
  
  const [department, setDepartment] = useState<Department | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadDepartment();
    }
  }, [id]);
  
  const loadDepartment = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await assetService.getDepartmentById(id!);
      setDepartment(data);
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      console.error('Error loading department:', err);
      setError('Failed to load department details');
    }
  };
  
  const handleEdit = () => {
    toEdit(id || '');
  };
  
  const handleViewHistory = () => {
    if (id) {
      navigate(`/departments/history/${id}`);
    }
  };

  const handleBackToListing = () => {
    backToListing();
  };
  
  // Loading state
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Department View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  // Error state
  if (error || !department) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBackToListing} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Department View
        </h3>
        <Alert severity="error">
          Error loading department details. Please try again later.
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
        Department View
      </h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">

          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <PermissionButton 
                  module="department"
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
          <div className={`${styles.departmentDetWrapper}`}>
            <div className={`${styles.departmentDetContainer} bordered r10`}>
              <h4>{department.department_code && `[${department.department_code}] `}{department.name}</h4>
              <section className={`border_bottom ${styles.departmentBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Department Name</label>
                    <h5 className="body1">{department.name}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Department Code</label>
                    <h5 className="body1">{department.department_code || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">{department?.description || '--'}</h5>
                  </div>
                </div>
              </section>

              <section className='border_bottom pb_30 pt_30'>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">{department.created_at ? new Date(department.created_at).toLocaleString() : 'Unknown'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">{department.created_by_detail?.name || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">{department.updated_at ? new Date(department.updated_at).toLocaleString() : 'Unknown'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">{department.updated_by_detail?.name || '--'}</h5>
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

export default DepartmentDetail;