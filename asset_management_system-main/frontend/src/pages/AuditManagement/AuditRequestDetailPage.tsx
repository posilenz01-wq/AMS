import React from 'react';
import { useParams } from 'react-router-dom';
import {
  Alert
} from '@mui/material';
import AuditRequestDetail from '../../components/audit/AuditRequestDetail';
import AuditSummary from '../../components/audit/AuditSummary';

const AuditRequestDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  if (!id) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">Audit Request Details</h3>
        <Alert severity="error" sx={{ mb: 3 }}>
          Invalid audit request ID
        </Alert>
      </div>
    );
  }
  
  return (
    <>
      <AuditRequestDetail auditRequestId={id} />

      {/* Display AuditSummary for completed audits */}
      <div style={{ marginTop: '24px' }}>
        <AuditSummary
          auditRequestId={id}
        />
      </div>
    </>
  );
};

export default AuditRequestDetailPage;