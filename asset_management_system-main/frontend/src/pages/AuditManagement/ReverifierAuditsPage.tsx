import React from 'react';
import { Box } from '@mui/material';
import ReverifierAuditList from '../../components/audit/ReverifierAuditList';

const ReverifierAuditsPage: React.FC = () => {
  return (
      <div className="appWrapper">
            <h3 className="pageTitle">Reverifier Audits</h3>
        <ReverifierAuditList />
      </div>
  );
};

export default ReverifierAuditsPage;