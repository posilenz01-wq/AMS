import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';

const ActivitySLAReportPage: React.FC = () => {
  return (
    <GenericReportPage
      title="Activity SLA Reports"
      reportKey="report_activity_sla"
      route="/reports/activity-sla"
    />
  );
};

export default ActivitySLAReportPage;