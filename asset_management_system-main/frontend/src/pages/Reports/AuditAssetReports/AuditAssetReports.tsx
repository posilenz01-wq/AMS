import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const AssetAssetReports: React.FC = () => {
  return (
    <GenericReportPage
      title="Audit Asset Reports"
      reportKey="report_audit_asset_v1"
      route="/reports/audit-asset"
    />
  );
};

export default AssetAssetReports;