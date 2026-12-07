import React from "react";
import GenericReportPage from "@/components/reports/GenericReportPage/GenericReportPage";

const AuditRequestReports: React.FC = () => {
  return (
    <GenericReportPage
      title="Audit Request Reports"
      reportKey="report_audit_request"
      route="/reports/audit-request"
    />
  );
};

export default AuditRequestReports;