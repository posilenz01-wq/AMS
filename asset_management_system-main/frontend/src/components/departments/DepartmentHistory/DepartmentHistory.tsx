import {
    ArrowBack as ArrowBackIcon,
    History as HistoryIcon
} from '@mui/icons-material';
import {
    Box,
    Button,
    Card,
    CardContent,
    CircularProgress,
    Container,
    Grid,
    Paper,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { DepartmentChangeHistory } from '../../../types/asset.types';
import { formatDate as formatDateUtil } from '../../../utils/formatters';

interface DepartmentHistoryProps {
  departmentId?: string;
}

const DepartmentHistory: React.FC<DepartmentHistoryProps> = ({ departmentId: propDepartmentId }) => {
  const navigate = useNavigate();
  const { id: urlDepartmentId } = useParams<{ id: string }>();
  
  const departmentId = propDepartmentId || urlDepartmentId;
  
  const [departmentName, setDepartmentName] = useState<string>('');
  const [history, setHistory] = useState<DepartmentChangeHistory[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (departmentId) {
      loadDepartmentHistory();
    }
  }, [departmentId]);
  
  const loadDepartmentHistory = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await assetService.getDepartmentHistory(departmentId!);
      setDepartmentName(data.name);
      setHistory(data.changes);
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      console.error('Error loading department history:', err);
      setError('Failed to load department history');
    }
  };
  
  const handleBack = () => {
    navigate(`/departments/${departmentId}`);
  };
  
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'MMM d, yyyy h:mm a', dateString);
  
  const formatFieldName = (fieldName: string) => {
    // Convert snake_case or camelCase to Title Case with spaces
    return fieldName
      .replace(/_/g, ' ')
      .replace(/([A-Z])/g, ' $1')
      .replace(/^./, str => str.toUpperCase());
  };
  
  const renderFieldValue = (value: string | null) => {
    if (value === null || value === undefined || value === '') {
      return <Typography variant="body2" color="text.secondary">None</Typography>;
    }
    
    // Handle boolean values
    if (value === 'true') return 'Yes';
    if (value === 'false') return 'No';
    
    return value;
  };
  
  if (loading) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: 4, mb: 4 }}>
        <Grid container spacing={3} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              startIcon={<ArrowBackIcon />}
              onClick={handleBack}
            >
              Back to Department
            </Button>
          </Grid>
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              Department History
            </Typography>
            <Typography variant="subtitle1">
              {departmentName}
            </Typography>
          </Grid>
          <Grid item>
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <HistoryIcon color="action" sx={{ mr: 1 }} />
              <Typography variant="body2" color="text.secondary">
                {history.length} changes recorded
              </Typography>
            </Box>
          </Grid>
        </Grid>
      </Box>
      
      {error ? (
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error}</Typography>
        </Paper>
      ) : history.length === 0 ? (
        <Card>
          <CardContent>
            <Typography>No history records found for this department.</Typography>
          </CardContent>
        </Card>
      ) : (
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Date & Time</TableCell>
                <TableCell>Changed By</TableCell>
                <TableCell>Field</TableCell>
                <TableCell>Old Value</TableCell>
                <TableCell>New Value</TableCell>
                <TableCell>Reason</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {history.map((record) => (
                <TableRow key={record.id}>
                  <TableCell>{formatDate(record.changedAt)}</TableCell>
                  <TableCell>{record.changedBy?.name || 'System'}</TableCell>
                  <TableCell>{formatFieldName(record.fieldName)}</TableCell>
                  <TableCell>{renderFieldValue(record.oldValue)}</TableCell>
                  <TableCell>{renderFieldValue(record.newValue)}</TableCell>
                  <TableCell>{record.changeReason || '-'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Container>
  );
};

export default DepartmentHistory;