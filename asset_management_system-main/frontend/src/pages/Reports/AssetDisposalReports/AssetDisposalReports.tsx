import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';

const AssetDisposalReports: React.FC = () => {
  return (
    <GenericReportPage
      title="Asset Disposal Reports"
      reportKey="report_asset_disposal"
      route="/reports/asset-disposal"
    />
  );
};

export default AssetDisposalReports;