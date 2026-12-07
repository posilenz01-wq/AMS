import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import assetService from '../../services/assetService';
import { AssetCategoryHistoryResponse } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import CommonHistory from '@/components/CommonHistory';

const AssetCategoryHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id: assetCategoryId } = useParams<{ id: string }>();

  const { backToListing } = useAutoPaginationNavigation(
    navigate,
    '/asset-categories'
  );

  const [historyData, setHistoryData] =
    useState<AssetCategoryHistoryResponse>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAssetCategoryHistory = useCallback(async () => {
    if (!assetCategoryId) return;

    try {
      setLoading(true);
      setError(null);

      const data =
        await assetService.getAssetCategoryHistory(assetCategoryId);

      setHistoryData(
        data.filter(item => item.history_type === '~')
      );
    } catch (err) {
      console.error('Error loading asset category history:', err);
      setError('Failed to load asset category history');
    } finally {
      setLoading(false);
    }
  }, [assetCategoryId]);

  useEffect(() => {
    if (assetCategoryId) {
      loadAssetCategoryHistory();
    }
  }, [assetCategoryId, loadAssetCategoryHistory]);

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
      title="Asset Category History"
      loading={loading}
      error={error}
      backToListing={backToListing}
      fieldChanges={allFieldChanges}
      emptyMessage="No history records found for this asset category."
    />
  );
};

export default AssetCategoryHistory;