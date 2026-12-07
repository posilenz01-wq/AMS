import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import assetService from '../../services/assetService';
import { LocationHistoryResponse } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import CommonHistory from '@/components/CommonHistory';

const AssetConditionHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id: assetConditionId } = useParams<{ id: string }>();

  const { backToListing } = useAutoPaginationNavigation(
    navigate,
    '/asset-conditions'
  );

  const [historyData, setHistoryData] =
    useState<LocationHistoryResponse>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAssetConditionHistory = useCallback(async () => {
    if (!assetConditionId) return;

    try {
      setLoading(true);
      setError(null);

      const data =
        await assetService.getAssetConditionHistory(assetConditionId);

      setHistoryData(
        data.filter(item => item.history_type === '~')
      );
    } catch (err) {
      console.error('Error loading asset condition history:', err);
      setError('Failed to load asset condition history');
    } finally {
      setLoading(false);
    }
  }, [assetConditionId]);

  useEffect(() => {
    if (assetConditionId) {
      loadAssetConditionHistory();
    }
  }, [assetConditionId, loadAssetConditionHistory]);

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
      title="Asset Condition History"
      loading={loading}
      error={error}
      backToListing={backToListing}
      fieldChanges={allFieldChanges}
      emptyMessage="No history records found for this asset condition."
    />
  );
};

export default AssetConditionHistory;