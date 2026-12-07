import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import assetService from '../../services/assetService';
import { SupplierHistoryResponse } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import CommonHistory from '@/components/CommonHistory';

const SupplierHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id: supplierId } = useParams<{ id: string }>();

  const { backToListing } = useAutoPaginationNavigation(
    navigate,
    '/suppliers'
  );

  const [historyData, setHistoryData] =
    useState<SupplierHistoryResponse>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSupplierHistory = useCallback(async () => {
    if (!supplierId) return;

    try {
      setLoading(true);
      setError(null);

      const data =
        await assetService.getSupplierHistory(supplierId);

      setHistoryData(
        data.filter(item => item.history_type === '~')
      );
    } catch (err) {
      console.error('Error loading supplier history:', err);
      setError('Failed to load supplier history');
    } finally {
      setLoading(false);
    }
  }, [supplierId]);

  useEffect(() => {
    if (supplierId) {
      loadSupplierHistory();
    }
  }, [supplierId, loadSupplierHistory]);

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
      title="Supplier History"
      loading={loading}
      error={error}
      backToListing={backToListing}
      fieldChanges={allFieldChanges}
      emptyMessage="No history records found for this supplier."
    />
  );
};

export default SupplierHistory;