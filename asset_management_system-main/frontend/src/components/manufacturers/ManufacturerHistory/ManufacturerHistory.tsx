import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import assetService from '../../../services/assetService';
import { ManufacturerChangeHistory } from '../../../types/asset.types';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface HistoryResponse {
  id: string;
  name: string;
  changes: ManufacturerChangeHistory[];
}

const ManufacturerHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [historyData, setHistoryData] = useState<HistoryResponse | null>(null);
  
  useEffect(() => {
    if (id) {
      loadManufacturerHistory(id);
    }
  }, [id]);
  
  const loadManufacturerHistory = async (manufacturerId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getManufacturerHistory(manufacturerId);
      setHistoryData(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load manufacturer history');
      console.error('Error loading manufacturer history:', err);
    }
  };
  
  const handleBack = () => {
    navigate(`/manufacturers/${id}`);
  };
  
  const formatDateTime = (dateTimeString: string) => formatDateUtil(dateTimeString, 'M/d/yyyy, h:mm:ss a', 'Invalid Date');
  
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
        <Button
          variant="outlined"
          startIcon={<ArrowBackIcon />}
          onClick={handleBack}
          sx={{ mb: 2 }}
        >
          Back to Manufacturer
        </Button>
        
        <Typography variant="h4" component="h1" gutterBottom>
          Change History: {historyData?.name}
        </Typography>
      </Box>
      
      {error && (
        <Paper sx={{ p: 3, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error}</Typography>
        </Paper>
      )}
      
      {historyData && historyData.changes.length === 0 ? (
        <Card>
          <CardContent>
            <Typography>No change history found for this manufacturer.</Typography>
          </CardContent>
        </Card>
      ) : (
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Date & Time</TableCell>
                <TableCell>Field</TableCell>
                <TableCell>Old Value</TableCell>
                <TableCell>New Value</TableCell>
                <TableCell>Changed By</TableCell>
                <TableCell>Reason</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {historyData?.changes.map((change) => (
                <TableRow key={change.id}>
                  <TableCell>{formatDateTime(change.changedAt)}</TableCell>
                  <TableCell>
                    {change.fieldName.charAt(0).toUpperCase() + change.fieldName.slice(1).replace(/([A-Z])/g, ' $1')}
                  </TableCell>
                  <TableCell>{change.oldValue || '-'}</TableCell>
                  <TableCell>{change.newValue || '-'}</TableCell>
                  <TableCell>{change.changedBy?.name || '-'}</TableCell>
                  <TableCell>{change.changeReason || '-'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Container>
  );
};

export default ManufacturerHistory;