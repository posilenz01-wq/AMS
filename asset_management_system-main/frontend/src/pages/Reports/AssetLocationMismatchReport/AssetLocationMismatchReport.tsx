import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const AssetLocationMismatchReport: React.FC = () => {
  return (
    <GenericReportPage
      title="Asset Location Mismatch Report"
      reportKey="report_asset_location_mismatch"
      route="/reports/asset-location-mismatch"
    />
  );
};

export default AssetLocationMismatchReport;
