import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import CostTemplateForm from '../../components/costTemplates/CostTemplateForm';
import { CostTemplate } from '../../types/schedule.types';
import scheduleService from '../../services/scheduleService';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

const CostTemplateCreatePage: React.FC = () => {
  const navigate = useNavigate();
  // Auto pagination navigation for returning to cost templates with preserved state
  const { toListing } = useCompletePaginationNavigation(navigate, '/cost-templates');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const handleSubmit = async (data: Partial<CostTemplate>) => {

    try {
      setIsSubmitting(true);
      setError(null);
      setFieldErrors({});

      const result = await scheduleService.createCostTemplate(data);

      setIsSubmitting(false);

      // Navigate to the detail page
      navigate(`/cost-templates/${result.id}`);
    } catch (err: unknown) {
      setIsSubmitting(false);
      console.error('Error creating cost template:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else {
        setError(message || 'Failed to create cost template');
      }
    }
  };

  const handleCancel = () => {
    // Navigate back to the list page
    toListing();
  };

  return (
    <>
      <div
          className="appWrapper"
          style={{
            height: 'calc(100vh - 116px)',
            overflowY: 'auto',
            marginBottom: '25px'
          }}
      >
        <h3 className="pageTitle">Create Cost Template</h3>
        <CostTemplateForm
          onSubmit={handleSubmit}
          onCancel={handleCancel}
          isSubmitting={isSubmitting}
          error={error || undefined}
          fieldErrors={fieldErrors}
        />
      </div>
    </>
  );
};

export default CostTemplateCreatePage;