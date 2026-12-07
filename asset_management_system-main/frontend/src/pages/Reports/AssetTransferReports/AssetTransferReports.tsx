import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';

const AssetTransferReports: React.FC = () => {
 
  return (
    <GenericReportPage
      title="Asset Transfer Reports"
      reportKey="report_asset_transfer"
      route="/reports/asset-transfer"
    />
  )
};

export default AssetTransferReports;