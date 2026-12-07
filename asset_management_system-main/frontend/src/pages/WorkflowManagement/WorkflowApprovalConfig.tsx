import { Button, Link, Typography } from '@mui/material';
import React from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import ApprovalLevelManager from '../../components/workflows/ApprovalLevelManager';
import { useGetWorkflowTemplateByIdQuery } from '../../store/api/workflowTemplateApi';
import Images from '@/assets/Images';
import styles from '../AssetManagement/AssetCreate/AssetCreate.module.scss';

const WorkflowApprovalConfig: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  
  const { data: workflowTemplate, isLoading, error } = useGetWorkflowTemplateByIdQuery(id || '');
  
  const handleBack = () => {
    // Check if we have pagination state to restore
    const state = location.state as any;
    if (state?.returnTo && state?.paginationState) {
      // Navigate back with pagination state restoration
      const { paginationState } = state;
      const queryParams = new URLSearchParams();
      
      if (paginationState.page > 0) queryParams.set('page', String(paginationState.page + 1));
      if (paginationState.rowsPerPage !== 10) queryParams.set('limit', String(paginationState.rowsPerPage));
      if (paginationState.searchTerm) queryParams.set('search', paginationState.searchTerm);
      if (paginationState.sortKey) queryParams.set('sortKey', paginationState.sortKey);
      if (paginationState.sortDirection) queryParams.set('sortDirection', paginationState.sortDirection);
      
      // Add filters
      if (paginationState.filters) {
        Object.entries(paginationState.filters).forEach(([key, value]) => {
          if (value && value !== '') {
            queryParams.set(key, String(value));
          }
        });
      }
      
      const queryString = queryParams.toString();
      navigate(`${state.returnTo}${queryString ? `?${queryString}` : ''}`);
    } else {
      navigate('/workflow-templates');
    }
  };
  
  if (isLoading) {
    return (
      <div className={`appWrapper ${styles.addAssetContainer}`}>
        <Typography>Loading...</Typography>
      </div>
    );
  }
  
  if (error || !workflowTemplate) {
    return (
      <div className={`appWrapper ${styles.addAssetContainer}`}>
        <Typography color="error">
          Error loading workflow template. Please try again.
        </Typography>
        <Button
          variant="outlined"
          onClick={handleBack}
          sx={{ mt: 2 }}
        >
          Back to Template
        </Button>
      </div>
    );
  }
  
  return (
    <div className={`appWrapper ${styles.addAssetContainer}`}>
      <h3 className="pageTitle">
        <Link onClick={handleBack} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Approval Configuration: {workflowTemplate.name}
      </h3>

      <div className={styles.singlePageForm}>
        <div className={styles.formContent}>
          <ApprovalLevelManager
            workflowTemplateId={id || ''}
            workflowTemplateName={workflowTemplate.name}
            workflowTemplateEntityType={workflowTemplate.entity_type || ''}
            workflowTemplateEventType={workflowTemplate.event_type || ''}
          />
        </div>
      </div>
    </div>
  );
};

export default WorkflowApprovalConfig;