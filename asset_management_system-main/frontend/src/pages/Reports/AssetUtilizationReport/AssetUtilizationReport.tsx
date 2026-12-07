import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';

const AssetUtilizationReport: React.FC = () => {
  return (
    <GenericReportPage
      title="Asset Utilization Reports"
      reportKey="report_asset_utilization"
      route="/reports/asset-utilization"
    />
  );
};

export default AssetUtilizationReport;