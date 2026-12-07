import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const ReaderWiseAssetReport: React.FC = () => {
  return (
    <GenericReportPage
      title="Reader-wise Asset Report - Entry and Exit"
      reportKey="report_reader_wise_asset"
      route="/reports/reader-wise-asset"
    />
  );
};

export default ReaderWiseAssetReport;
