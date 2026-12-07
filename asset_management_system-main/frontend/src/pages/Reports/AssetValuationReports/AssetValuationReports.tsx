import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const AssetTaggingReports: React.FC = () => {
  return (
    <GenericReportPage
      title="Asset Valuation Reports"
      reportKey="report_asset_valuation"
      route="/reports/asset-valuation"
    />
  );
};

export default AssetTaggingReports;