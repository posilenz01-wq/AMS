import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import CostTemplateForm from '../../components/costTemplates/CostTemplateForm';
import { CostTemplate } from '../../types/schedule.types';
import scheduleService from '../../services/scheduleService';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

const CostTemplateEditPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  // Auto pagination navigation for returning to cost templates with preserved state
  const { toListing } = useCompletePaginationNavigation(navigate, '/cost-templates');
  
  const [costTemplate, setCostTemplate] = useState<CostTemplate | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    const fetchCostTemplate = async () => {
      if (!id) return;

      try {
        setIsLoading(true);
        setError(null);
        const data = await scheduleService.getCostTemplateById(id);
        setCostTemplate(data);
        setIsLoading(false);
      } catch (err) {
        setIsLoading(false);
        setError('Failed to load cost template');
        console.error('Error loading cost template:', err);
      } finally {
        setIsLoading(false);
      }
    };

    fetchCostTemplate();
  }, [id]);

  const handleSubmit = async (data: Partial<CostTemplate>) => {
    if (!id) {
      setError('No template ID');
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      setFieldErrors({});

      const result = await scheduleService.updateCostTemplate(id, data);

      setIsSubmitting(false);

      // Navigate to the detail page
      navigate(`/cost-templates/${result.id}`);
    } catch (err: unknown) {
      setIsSubmitting(false);
      console.error('Error updating cost template:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else {
        setError(message || 'Failed to update cost template');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancel = () => {
    // Navigate back to the detail page or list page
    if (id) {
      navigate(`/cost-templates/${id}`);
    } else {
      toListing();
    }
  };

  if (isLoading) {
    return <div>Loading...</div>;
  }

  if (!costTemplate && !isLoading) {
    return <div>Cost template not found</div>;
  }

  return (
    <>
      <div className="appWrapper">
        <h3 className="pageTitle">Edit Cost Template</h3>
        {costTemplate && (
          <CostTemplateForm
            initialData={costTemplate}
            onSubmit={handleSubmit}
            onCancel={handleCancel}
            isSubmitting={isSubmitting}
            error={error || undefined}
            fieldErrors={fieldErrors}
          />
        )}
      </div>
    </>
  );
};

export default CostTemplateEditPage;