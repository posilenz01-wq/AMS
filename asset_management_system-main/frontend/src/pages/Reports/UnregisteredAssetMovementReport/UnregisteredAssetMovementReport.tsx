import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const UnregisteredAssetMovementReport: React.FC = () => {
  return (
    <GenericReportPage
      title="Unregistered Asset Movement Report"
      reportKey="report_unregistered_asset_movement"
      route="/reports/unregistered-asset-movement"
    />
  );
};

export default UnregisteredAssetMovementReport;
