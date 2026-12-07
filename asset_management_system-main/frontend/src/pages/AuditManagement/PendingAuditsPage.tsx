import React from 'react';
import PendingAuditList from '../../components/audit/PendingAuditList';

const PendingAuditsPage: React.FC = () => {
  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Pending Audits</h3>
      <PendingAuditList />
    </div>
  );
};

export default PendingAuditsPage;
