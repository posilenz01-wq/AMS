import { Box, Container, Tab, Tabs, Typography } from '@mui/material';
import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import WorkflowTransactionDetail from '../../components/workflows/WorkflowTransactionDetail';
import WorkflowTransactionList from '../../components/workflows/WorkflowTransactionList';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel = ({ children, value, index, ...other }: TabPanelProps): React.ReactElement => {
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`transaction-tabpanel-${index}`}
      aria-labelledby={`transaction-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ py: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
};

const a11yProps = (index: number) => {
  return {
    id: `transaction-tab-${index}`,
    'aria-controls': `transaction-tabpanel-${index}`,
  };
};

const WorkflowTransactionDashboard = (): React.ReactElement => {
  const navigate = useNavigate();
  const { id } = useParams<{ id?: string }>();
  
  // Initialize pagination navigation for back navigation
  const pagination = useCompletePaginationNavigation(
    navigate,
    '/approval-tasks/workflow-transactions'
  );
  
  // State
  const [tabValue, setTabValue] = useState(0);
  
  // Handle tab change
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  
  // If a transaction ID is provided, show the transaction detail view
  if (id) {
    return (
      <Container maxWidth="lg">
        <WorkflowTransactionDetail
          transactionId={id}
          onBack={pagination.backToListing}
        />
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4, mt: 4 }}>
        <Typography variant="h4" gutterBottom>
          Workflow Transactions
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Track the status of your workflow requests and view transaction history.
        </Typography>
      </Box>
      
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabValue} onChange={handleTabChange} aria-label="workflow transaction tabs">
          <Tab
            label="My Transactions"
            {...a11yProps(0)}
          />
          <Tab 
            label="All Transactions" 
            {...a11yProps(1)} 
          />
        </Tabs>
      </Box>
      
      <TabPanel value={tabValue} index={0}>
        <WorkflowTransactionList
          filterByUser={true}
        />
      </TabPanel>
      
      <TabPanel value={tabValue} index={1}>
        <WorkflowTransactionList
          filterByUser={false}
        />
      </TabPanel>
    </Container>
  );
};

export default WorkflowTransactionDashboard;