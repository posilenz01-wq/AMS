import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const AssetTaggingReports: React.FC = () => {
  return (
    <GenericReportPage
      title="Asset Tagging Reports"
      reportKey="report_asset_tagging"
      route="/reports/asset-tagging"
    />
  );
};

export default AssetTaggingReports;