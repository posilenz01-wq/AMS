import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import assetService from '../../services/assetService';
import { ManufacturerHistoryResponse } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import CommonHistory from '@/components/CommonHistory';

const ManufacturerHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id: modelId } = useParams<{ id: string }>();

  const { backToListing } = useAutoPaginationNavigation(
    navigate,
    '/manufacturers'
  );

  const [historyData, setHistoryData] =
    useState<ManufacturerHistoryResponse>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadManufacturerHistory = useCallback(async () => {
    if (!modelId) return;

    try {
      setLoading(true);
      setError(null);

      const data =
        await assetService.getManufacturerHistory(modelId);

      setHistoryData(
        data.filter(item => item.history_type === '~')
      );
    } catch (err) {
      console.error('Error loading manufacturer history:', err);
      setError('Failed to load manufacturer history');
    } finally {
      setLoading(false);
    }
  }, [modelId]);

  useEffect(() => {
    if (modelId) {
      loadManufacturerHistory();
    }
  }, [modelId, loadManufacturerHistory]);

  const allFieldChanges = historyData.flatMap(historyItem =>
    historyItem.field_changes.map(fieldChange => ({
      ...fieldChange,
      changed_by: historyItem.changed_by?.username || '-',
      change_reason: historyItem.change_reason,
      history_date: historyItem.history_date,
    }))
  );

  return (
    <CommonHistory
      title="Manufacturer History"
      loading={loading}
      error={error}
      backToListing={backToListing}
      fieldChanges={allFieldChanges}
      emptyMessage="No history records found for this manufacturer."
    />
  );
};

export default ManufacturerHistory;