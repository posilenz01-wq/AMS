import React from 'react';
import { Container } from '@mui/material';
import TenantForm from '../TenantForm/TenantForm';

const TenantCreate: React.FC = () => {
  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <TenantForm />
    </Container>
  );
};

export default TenantCreate;