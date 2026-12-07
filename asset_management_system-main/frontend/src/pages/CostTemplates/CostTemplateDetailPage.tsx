import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import CostTemplateDetail from '../../components/costTemplates/CostTemplateDetail';
import { CostTemplate } from '../../types/schedule.types';
import scheduleService from '../../services/scheduleService';

const CostTemplateDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  const [costTemplate, setCostTemplate] = useState<CostTemplate | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchCostTemplate = async () => {
      if (!id) {
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setError(null);

        const data = await scheduleService.getCostTemplateById(id);
        setCostTemplate(data);
      } catch (err) {
        setError('Failed to load cost template details');
        console.error('Error loading cost template:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchCostTemplate();
  }, [id]);

  return (
    <CostTemplateDetail
      costTemplate={costTemplate}
      loading={loading}
      error={error}
    />
  );
};

export default CostTemplateDetailPage;