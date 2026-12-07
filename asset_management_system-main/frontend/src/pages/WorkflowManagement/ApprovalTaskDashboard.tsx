import { Notifications as NotificationsIcon } from '@mui/icons-material';
import { Badge, Box, Container, Tab, Tabs, Typography } from '@mui/material';
import React, { useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import ApprovalTaskDetail from '../../components/workflows/ApprovalTaskDetail';
import ApprovalTaskList from '../../components/workflows/ApprovalTaskList';
import { useGetPendingTaskCountQuery } from '../../store/api/approvalTaskApi';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index, ...other }) => {
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`approval-tabpanel-${index}`}
      aria-labelledby={`approval-tab-${index}`}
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
    id: `approval-tab-${index}`,
    'aria-controls': `approval-tabpanel-${index}`,
  };
};

const ApprovalTaskDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { taskId } = useParams<{ taskId?: string }>();
  
  // Auto pagination navigation
  const pagination = useCompletePaginationNavigation(navigate, '/approval-tasks', {
    defaultPage: 0,
    defaultRowsPerPage: 10,
  });
  
  // API queries
  const { data: pendingTaskCount } = useGetPendingTaskCountQuery();
  
  // Handle tab change
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  // Handle view task - uses pagination navigation to preserve state
  const handleViewTask = (taskId: string) => {
    pagination.toDetail(taskId);
  };
  
  // Handle back from task detail - uses pagination navigation to restore state
  const handleBackFromDetail = () => {
    pagination.backToListing();
  };

  // Get status filter based on tab
  const getStatusFilter = (tabIndex: number) => {
    switch (tabIndex) {
      case 0:
        return 'pending';
      case 1:
        return undefined;  // undefined for all tasks (no filter)
      case 2:
        return 'approved';
      case 3:
        return 'rejected';
      default:
        return 'pending';
    }
  };

  const [searchParams] = useSearchParams();

  const getInitialTab = () => {
    const tab = searchParams.get('tab');

    switch (tab) {
      case 'pending':
        return 0;
      case 'all':
        return 1;
      case 'approved':
        return 2;
      case 'rejected':
        return 3;
      default:
        return 0;
    }
  };

  const [tabValue, setTabValue] = useState(getInitialTab);
  
  // If a task ID is provided, show the task detail view
  if (taskId) {
    return (
      <Container maxWidth="lg">
        <ApprovalTaskDetail taskId={taskId} onBack={handleBackFromDetail} />
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4,mt: 4 }}>
        <Typography variant="h4" gutterBottom>
          Approval Tasks
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Manage your approval tasks and take actions on pending requests.
        </Typography>
      </Box>
      
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabValue} onChange={handleTabChange} aria-label="approval task tabs">
          <Tab 
            label={
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Badge 
                  badgeContent={pendingTaskCount?.count || 0} 
                  color="error"
                  sx={{ mr: 1 }}
                >
                  <NotificationsIcon />
                </Badge>
                Pending Tasks
              </Box>
            } 
            {...a11yProps(0)} 
          />
          <Tab label="All Tasks" {...a11yProps(1)} />
          <Tab label="Approved Tasks" {...a11yProps(2)} />
          <Tab label="Rejected Tasks" {...a11yProps(3)} />
        </Tabs>
      </Box>
      
      <TabPanel value={tabValue} index={0}>
        <ApprovalTaskList
          onViewTask={handleViewTask}
          initialFilters={{ status: getStatusFilter(0) }}
          showCheckboxSelect={true}
          hideFilters={true}
          useUrlNavigation={true}
        />
      </TabPanel>
      
      <TabPanel value={tabValue} index={1}>
        <ApprovalTaskList
          onViewTask={handleViewTask}
          initialFilters={{ status: getStatusFilter(1) }}
          showCheckboxSelect={true}
          hideFilters={true}
          useUrlNavigation={true}
        />
      </TabPanel>
      
      <TabPanel value={tabValue} index={2}>
        <ApprovalTaskList
          onViewTask={handleViewTask}
          initialFilters={{ status: getStatusFilter(2) }}
          showCheckboxSelect={false}
          hideFilters={true}
          useUrlNavigation={true}
        />
      </TabPanel>
      
      <TabPanel value={tabValue} index={3}>
        <ApprovalTaskList
          onViewTask={handleViewTask}
          initialFilters={{ status: getStatusFilter(3) }}
          showCheckboxSelect={false}
          hideFilters={true}
          useUrlNavigation={true}
        />
      </TabPanel>
    </Container>
  );
};

export default ApprovalTaskDashboard;