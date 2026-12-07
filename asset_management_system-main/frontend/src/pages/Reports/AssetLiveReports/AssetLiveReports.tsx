import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';


const AssetLiveReports: React.FC = () => {

  return (
    <GenericReportPage
      title="Asset Live Reports"
      reportKey="report_asset_live"
      route="/reports/asset-live"
    />
  )
};

export default AssetLiveReports;