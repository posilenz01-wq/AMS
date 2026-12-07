import {
    FileDownload as DownloadIcon,
    KeyboardArrowUp as ExpandLessIcon,
    KeyboardArrowDown as ExpandMoreIcon,
    Visibility as ViewIcon,
} from '@mui/icons-material';
import {
    Box,
    Breadcrumbs,
    Button,
    Chip,
    CircularProgress,
    Collapse,
    Container,
    IconButton,
    Link,
    Paper,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TablePagination,
    TableRow,
    Tooltip,
    Typography,
} from '@mui/material';
import { format } from 'date-fns';
import React, { useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import AuditTrailSearch, { AuditTrailSearchParams } from '../../components/audit/AuditTrailSearch';
import { useGenerateComplianceReportMutation, useGetAuditTrailQuery } from '../../store/api/workflowAuditTrailApi';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';

const WorkflowAuditTrail: React.FC = () => {
  const [searchParams, setSearchParams] = useState<AuditTrailSearchParams>({});
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [expandedRows, setExpandedRows] = useState<string[]>([]);
  
  // Query audit trail data
  const { data, isLoading, isFetching } = useGetAuditTrailQuery({
    ...searchParams,
    page: page + 1,
    page_size: rowsPerPage,
  });
  
  // Generate report mutation
  const [generateReport, { isLoading: isGeneratingReport }] = useGenerateComplianceReportMutation();

  const handleSearch = (params: AuditTrailSearchParams) => {
    setSearchParams(params);
    setPage(0);
  };

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleToggleRow = (id: string) => {
    setExpandedRows(prev => {
      if (prev.includes(id)) {
        return prev.filter(rowId => rowId !== id);
      } else {
        return [...prev, id];
      }
    });
  };

  const handleGenerateReport = async () => {
    try {
      const result = await generateReport({
        report_type: 'workflow_activity',
        ...searchParams,
        format: 'pdf',
      }).unwrap();
      
      // Open the report URL in a new tab
      if (result.report_url) {
        window.open(result.report_url, '_blank');
      }
    } catch (error) {
      console.error('Failed to generate report:', error);
    }
  };

  // Format action for display
  const formatAction = (action: string) => {
    return action.charAt(0).toUpperCase() + action.slice(1).replace(/_/g, ' ');
  };

  // Get color for action chip
  const getActionColor = (action: string): 'default' | 'primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' => {
    switch (action) {
      case 'create':
        return 'success';
      case 'update':
        return 'info';
      case 'delete':
        return 'error';
      case 'approve':
        return 'success';
      case 'reject':
        return 'error';
      case 'reassign':
        return 'warning';
      case 'escalate':
        return 'secondary';
      default:
        return 'default';
    }
  };

  return (
    <Container maxWidth="xl">
      <Box sx={{ py: 3 }}>
        <Breadcrumbs aria-label="breadcrumb" sx={{ mb: 2 }}>
          <Link component={RouterLink} to="/" color="inherit">
            Dashboard
          </Link>
          <Link component={RouterLink} to="/workflow-templates" color="inherit">
            Workflow Management
          </Link>
          <Typography color="text.primary">Audit Trail</Typography>
        </Breadcrumbs>
        
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Typography variant="h4">Workflow Audit Trail</Typography>
          <Button
            variant="contained"
            color="primary"
            startIcon={<DownloadIcon />}
            onClick={handleGenerateReport}
            disabled={isGeneratingReport}
          >
            {isGeneratingReport ? 'Generating...' : 'Generate Report'}
          </Button>
        </Box>
        
        <AuditTrailSearch onSearch={handleSearch} isLoading={isLoading || isFetching} />
        
        <Box sx={{ mt: 3 }}>
          {isLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : (
            <Paper>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell width="5%"></TableCell>
                      <TableCell width="15%">Timestamp</TableCell>
                      <TableCell width="15%">User</TableCell>
                      <TableCell width="15%">Entity Type</TableCell>
                      <TableCell width="15%">Entity ID</TableCell>
                      <TableCell width="15%">Action</TableCell>
                      <TableCell width="15%">IP Address</TableCell>
                      <TableCell width="5%">Details</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data && data.results.length > 0 ? (
                      data.results.map((record) => (
                        <React.Fragment key={record.id}>
                          <TableRow
                            hover
                            sx={{
                              '&:hover': {
                                backgroundColor: 'rgba(0, 0, 0, 0.04)',
                              },
                            }}
                          >
                            <TableCell>
                              <IconButton
                                size="small"
                                onClick={() => handleToggleRow(record.id)}
                              >
                                {expandedRows.includes(record.id) ? <ExpandLessIcon /> : <ExpandMoreIcon />}
                              </IconButton>
                            </TableCell>
                            <TableCell>
                              {format(new Date(record.timestamp), 'MMM d, yyyy h:mm:ss a')}
                            </TableCell>
                            <TableCell>
                              {record.user.username}
                              <Typography variant="caption" display="block" color="text.secondary">
                                {record.user.email}
                              </Typography>
                            </TableCell>
                            <TableCell>
                              {record.entity_type.replace(/_/g, ' ')}
                            </TableCell>
                            <TableCell>
                              <Tooltip title="View entity">
                                <Button
                                  size="small"
                                  startIcon={<ViewIcon />}
                                  component={RouterLink}
                                  to={`/${record.entity_type.replace(/_/g, '-')}s/${record.entity_id}`}
                                  sx={{ textTransform: 'none' }}
                                >
                                  {record.entity_id.substring(0, 8)}...
                                </Button>
                              </Tooltip>
                            </TableCell>
                            <TableCell>
                              <Chip
                                label={formatAction(record.action)}
                                color={getActionColor(record.action)}
                                size="small"
                              />
                            </TableCell>
                            <TableCell>{record.ip_address}</TableCell>
                            <TableCell>
                              <Tooltip title="View details">
                                <IconButton
                                  size="small"
                                  onClick={() => handleToggleRow(record.id)}
                                >
                                  <ViewIcon />
                                </IconButton>
                              </Tooltip>
                            </TableCell>
                          </TableRow>
                          
                          {/* Expanded row with details */}
                          <TableRow>
                            <TableCell colSpan={8} sx={{ py: 0 }}>
                              <Collapse in={expandedRows.includes(record.id)} timeout="auto" unmountOnExit>
                                <Box sx={{ p: 3 }}>
                                  <Typography variant="h6" gutterBottom>
                                    Change Details
                                  </Typography>
                                  
                                  <Box sx={{ display: 'flex', gap: 2 }}>
                                    <Box sx={{ flex: 1 }}>
                                      <Typography variant="subtitle2" gutterBottom>
                                        Before
                                      </Typography>
                                      <Paper
                                        variant="outlined"
                                        sx={{
                                          p: 2,
                                          backgroundColor: 'rgba(0, 0, 0, 0.02)',
                                          maxHeight: 300,
                                          overflow: 'auto',
                                        }}
                                      >
                                        <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                                          {JSON.stringify(record.before_state, null, 2)}
                                        </pre>
                                      </Paper>
                                    </Box>
                                    
                                    <Box sx={{ flex: 1 }}>
                                      <Typography variant="subtitle2" gutterBottom>
                                        After
                                      </Typography>
                                      <Paper
                                        variant="outlined"
                                        sx={{
                                          p: 2,
                                          backgroundColor: 'rgba(0, 0, 0, 0.02)',
                                          maxHeight: 300,
                                          overflow: 'auto',
                                        }}
                                      >
                                        <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                                          {JSON.stringify(record.after_state, null, 2)}
                                        </pre>
                                      </Paper>
                                    </Box>
                                  </Box>
                                  
                                  {record.metadata && Object.keys(record.metadata).length > 0 && (
                                    <Box sx={{ mt: 2 }}>
                                      <Typography variant="subtitle2" gutterBottom>
                                        Additional Information
                                      </Typography>
                                      <Paper
                                        variant="outlined"
                                        sx={{
                                          p: 2,
                                          backgroundColor: 'rgba(0, 0, 0, 0.02)',
                                        }}
                                      >
                                        <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                                          {JSON.stringify(record.metadata, null, 2)}
                                        </pre>
                                      </Paper>
                                    </Box>
                                  )}
                                  
                                  <Box sx={{ mt: 2 }}>
                                    <Typography variant="subtitle2" gutterBottom>
                                      Technical Details
                                    </Typography>
                                    <Typography variant="body2">
                                      User Agent: {record.user_agent}
                                    </Typography>
                                  </Box>
                                </Box>
                              </Collapse>
                            </TableCell>
                          </TableRow>
                        </React.Fragment>
                      ))
                    ) : (
                      <TableRow>
                        <TableCell colSpan={8} align="center">
                          <Typography variant="body1" sx={{ py: 3 }}>
                            No audit records found
                          </Typography>
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
              
              {data && (
                <TablePagination
                  rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                  component="div"
                  count={data.count}
                  rowsPerPage={rowsPerPage}
                  page={page}
                  onPageChange={handleChangePage}
                  onRowsPerPageChange={handleChangeRowsPerPage}
                />
              )}
            </Paper>
          )}
        </Box>
      </Box>
    </Container>
  );
};

export default WorkflowAuditTrail;