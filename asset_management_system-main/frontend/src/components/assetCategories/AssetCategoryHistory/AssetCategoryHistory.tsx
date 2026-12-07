import {
  ArrowBack as ArrowBackIcon,
  Edit as EditIcon,
  History as HistoryIcon
} from '@mui/icons-material';
import Timeline from '@mui/lab/Timeline';
import TimelineConnector from '@mui/lab/TimelineConnector';
import TimelineContent from '@mui/lab/TimelineContent';
import TimelineDot from '@mui/lab/TimelineDot';
import TimelineItem from '@mui/lab/TimelineItem';
import TimelineOppositeContent from '@mui/lab/TimelineOppositeContent';
import TimelineSeparator from '@mui/lab/TimelineSeparator';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  Grid,
  Paper,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { AssetCategoryChangeHistory } from '../../../types/asset.types';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface AssetCategoryHistoryData {
  id: string;
  name: string;
  changes: AssetCategoryChangeHistory[];
}

const AssetCategoryHistory: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const [historyData, setHistoryData] = useState<AssetCategoryHistoryData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (id) {
      loadAssetCategoryHistory(id);
    }
  }, [id]);
  
  const loadAssetCategoryHistory = async (categoryId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getAssetCategoryHistory(categoryId);
      setHistoryData(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load asset category history');
      console.error('Error loading asset category history:', err);
    }
  };
  
  const handleBack = () => {
    navigate(`/asset-categories/${id}`);
  };
  
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'M/d/yyyy, h:mm:ss a', 'Invalid Date');
  
  const getFieldLabel = (fieldName: string): string => {
    const fieldLabels: Record<string, string> = {
      name: 'Name',
      description: 'Description',
      company: 'Company',
      parent_category: 'Parent Category',
    };
    
    return fieldLabels[fieldName] || fieldName;
  };
  
  const formatValue = (fieldName: string, value: string | null): string => {
    if (value === null || value === undefined) return 'None';
    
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
  
  if (error || !historyData) {
    return (
      <Container maxWidth="lg">
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error || 'Asset category history not found'}</Typography>
        </Paper>
        <Box sx={{ mt: 2 }}>
          <Button variant="outlined" onClick={handleBack}>
            Back to Asset Category
          </Button>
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
              Back to Asset Category
            </Button>
          </Grid>
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              {historyData.name} - Change History
            </Typography>
          </Grid>
        </Grid>
      </Box>
      
      <Card>
        <CardContent>
          {historyData.changes.length === 0 ? (
            <Typography>No change history found for this asset category</Typography>
          ) : (
            <Timeline position="alternate">
              {historyData.changes.map((change, index) => (
                <TimelineItem key={change.id}>
                  <TimelineOppositeContent color="text.secondary">
                    {formatDate(change.changedAt)}
                  </TimelineOppositeContent>
                  <TimelineSeparator>
                    <TimelineDot color={index === 0 ? 'primary' : 'grey'}>
                      {index === 0 ? <HistoryIcon /> : <EditIcon />}
                    </TimelineDot>
                    {index < historyData.changes.length - 1 && <TimelineConnector />}
                  </TimelineSeparator>
                  <TimelineContent>
                    <Paper elevation={3} sx={{ p: 2 }}>
                      <Typography variant="h6" component="h3">
                        {getFieldLabel(change.fieldName)} Changed
                      </Typography>
                      <Typography>
                        From: {formatValue(change.fieldName, change.oldValue)}
                      </Typography>
                      <Typography>
                        To: {formatValue(change.fieldName, change.newValue)}
                      </Typography>
                      {change.changedBy && (
                        <Typography variant="body2" color="text.secondary">
                          Changed by: {change.changedBy.name || change.changedBy.username}
                        </Typography>
                      )}
                      {change.changeReason && (
                        <Box sx={{ mt: 1 }}>
                          <Typography variant="body2" color="text.secondary">
                            Reason: {change.changeReason}
                          </Typography>
                        </Box>
                      )}
                    </Paper>
                  </TimelineContent>
                </TimelineItem>
              ))}
            </Timeline>
          )}
        </CardContent>
      </Card>
    </Container>
  );
};

export default AssetCategoryHistory;