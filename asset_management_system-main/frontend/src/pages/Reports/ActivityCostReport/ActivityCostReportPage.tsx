import React from 'react';
import GenericReportPage from '@/components/reports/GenericReportPage/GenericReportPage';

const ActivityCostReportPage: React.FC = () => {
  return (
    <GenericReportPage
      title="Activity Cost Reports"
      reportKey="report_activity_cost"
      route="/reports/activity-cost"
    />
  );
};

export default ActivityCostReportPage;