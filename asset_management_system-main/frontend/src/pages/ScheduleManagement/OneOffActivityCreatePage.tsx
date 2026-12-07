import React, { useState, useRef } from 'react';
import {
  Button,
  CircularProgress,
  Snackbar,
  Alert,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import OneOffActivityForm from '../../components/activities/OneOffActivityForm';
import activityService, { OneOffActivityCreateInput } from '../../services/activityService';
import { useToast } from '../../components/common/Toast/ToastProvider';
import styles from '../AssetManagement/AssetCreate/AssetCreate.module.scss';

const OneOffActivityCreatePage: React.FC = () => {
  const navigate = useNavigate();
  const formRef = useRef<HTMLFormElement>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showError, setShowError] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const { showToast } = useToast();

  const handleSubmit = async (data: OneOffActivityCreateInput) => {
    setIsSubmitting(true);
    setShowError(false); // Clear any prior error state
    try {
      const result = await activityService.createOneOffActivity(data);
      console.log('One-off activity created successfully:', result);
      
      showToast(`Successfully created ${result.count} one-off activities`, 'success');
      
      // Navigate to activity list
      navigate('/schedule-management/activities');
    } catch (error) {
      console.error('Failed to create one-off activity:', error);
      setErrorMessage('Failed to create one-off activity. Please try again.');
      setShowError(true);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancel = () => {
    navigate('/schedule-management/activities');
  };

  return (
    <div className={`appWrapper ${styles.addAssetContainer}`}>
      <h3 className="pageTitle">Create One-Off Activity</h3>

      <div className={styles.singlePageForm}>
        <div className={styles.formContent}>
          <OneOffActivityForm
            onSubmit={handleSubmit}
            isSubmitting={isSubmitting}
            formRef={formRef}
          />
        </div>

        {/* Sticky Footer */}
        <div className={styles.stickyFooter} style={{ marginTop: '10px' }}>
          <Button
            variant="outlined"
            onClick={handleCancel}
          >
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={() => {
              // Trigger form submission using the form ref
              if (formRef.current) {
                formRef.current.requestSubmit();
              }
            }}
            disabled={isSubmitting}
            className="button button__solid--primary"
          >
            {isSubmitting ? <CircularProgress size={24}/> : "Create One-Off Activity"}
          </Button>
        </div>
      </div>

      {/* Error Snackbar */}
      <Snackbar
        open={showError}
        autoHideDuration={6000}
        onClose={() => setShowError(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={() => setShowError(false)} severity="error">
          {errorMessage}
        </Alert>
      </Snackbar>
    </div>
  );
};

export default OneOffActivityCreatePage;