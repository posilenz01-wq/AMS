import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import assetService from '../../services/assetService';
import { AssetStatusHistoryResponse } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import CommonHistory from '@/components/CommonHistory';

const AssetStatusHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id: assetStatusId } = useParams<{ id: string }>();

  const { backToListing } = useAutoPaginationNavigation(
    navigate,
    '/asset-statuses'
  );

  const [historyData, setHistoryData] =
    useState<AssetStatusHistoryResponse>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAssetStatusHistory = useCallback(async () => {
    if (!assetStatusId) return;

    try {
      setLoading(true);
      setError(null);

      const data =
        await assetService.getAssetStatusHistory(assetStatusId);

      setHistoryData(
        data.filter(item => item.history_type === '~')
      );
    } catch (err) {
      console.error('Error loading asset status history:', err);
      setError('Failed to load asset status history');
    } finally {
      setLoading(false);
    }
  }, [assetStatusId]);

  useEffect(() => {
    if (assetStatusId) {
      loadAssetStatusHistory();
    }
  }, [assetStatusId, loadAssetStatusHistory]);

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
      title="Asset Status History"
      loading={loading}
      error={error}
      backToListing={backToListing}
      fieldChanges={allFieldChanges}
      emptyMessage="No history records found for this asset status."
    />
  );
};

export default AssetStatusHistory;