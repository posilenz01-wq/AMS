import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  Container,
  Grid,
  Tab,
  Tabs,
  Typography,
  CircularProgress,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import { RFIDReader, HandheldReader, FixedReader } from '../../types/rfid';
import rfidService from '../../services/rfidService';
import ReaderList from './components/ReaderList';
import ReaderTypeList from './components/ReaderTypeList';
import { useSnackbar } from 'notistack';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/ instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`rfid-tabpanel-${index}`}
      aria-labelledby={`rfid-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

function a11yProps(index: number) {
  return {
    id: `rfid-tab-${index}`,
    'aria-controls': `rfid-tabpanel-${index}`,
  };
}

const RFIDManagementPage: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [readers, setReaders] = useState<RFIDReader[]>([]);
  const [handheldReaders, setHandheldReaders] = useState<HandheldReader[]>([]);
  const [fixedReaders, setFixedReaders] = useState<FixedReader[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const { enqueueSnackbar } = useSnackbar();
  const navigate = useNavigate();

  useEffect(() => {
    fetchReaders();
  }, []);

  const fetchReaders = async () => {
    setLoading(true);
    try {
      const [readersResponse, handheldResponse, fixedResponse] = await Promise.all([
        rfidService.getReaders(),
        rfidService.getHandheldReaders(),
        rfidService.getFixedReaders(),
      ]);

      // Handle regular readers response
      const readersData = readersResponse.data;
      
      // Log the response to debug
      console.log('All readers response:', readersData);
      
      // Ensure we always set an array to readers
      if (readersData && 'results' in readersData && Array.isArray(readersData.results)) {
        // If it's a paginated response with results array
        setReaders(readersData.results);
      } else if (Array.isArray(readersData)) {
        // If it's a direct array response
        setReaders(readersData as RFIDReader[]);
      } else {
        // If we can't determine the structure, initialize with empty array
        console.error('Unexpected readers response format:', readersData);
        setReaders([]);
      }
      
      // Handle handheld readers response
      const handheldData = handheldResponse.data;
      
      // Log the response to debug
      console.log('Handheld readers response:', handheldData);
      
      // Ensure we always set an array to handheldReaders
      if (handheldData && 'results' in handheldData && Array.isArray(handheldData.results)) {
        // If it's a paginated response with results array
        setHandheldReaders(handheldData.results);
      } else if (Array.isArray(handheldData)) {
        // If it's a direct array response
        setHandheldReaders(handheldData as HandheldReader[]);
      } else {
        // If we can't determine the structure, initialize with empty array
        console.error('Unexpected handheld readers response format:', handheldData);
        setHandheldReaders([]);
      }
      
      // Handle fixed readers paginated response
      const fixedData = fixedResponse.data;
      
      // Log the response to debug
      console.log('Fixed readers response:', fixedData);
      
      // Ensure we always set an array to fixedReaders
      if (fixedData && 'results' in fixedData && Array.isArray(fixedData.results)) {
        // If it's a paginated response with results array
        setFixedReaders(fixedData.results);
      } else if (Array.isArray(fixedData)) {
        // If it's a direct array response
        setFixedReaders(fixedData as FixedReader[]);
      } else {
        // If we can't determine the structure, initialize with empty array
        console.error('Unexpected fixed readers response format:', fixedData);
        setFixedReaders([]);
      }
    } catch (error) {
      console.error('Error fetching readers:', error);
      enqueueSnackbar('Failed to load RFID readers', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleAddReader = (type: string) => {
    navigate(`/rfid-management/add-reader/${type}`);
  };

  const handleEditReader = (id: string) => {
    navigate(`/rfid-management/edit-reader/${id}`);
  };

  const handleDeleteReader = async (id: string) => {
    try {
      await rfidService.deleteReader(id);
      enqueueSnackbar('Reader deleted successfully', { variant: 'success' });
      fetchReaders();
    } catch (error) {
      console.error('Error deleting reader:', error);
      enqueueSnackbar('Failed to delete reader', { variant: 'error' });
    }
  };

  const handleAssignLocation = (id: string) => {
    navigate(`/rfid-management/assign-location/${id}`);
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ my: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          RFID Reader Management
        </Typography>

        <Card>
          <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
            <Tabs
              value={tabValue}
              onChange={handleTabChange}
              aria-label="RFID management tabs"
            >
              <Tab label="All Readers" {...a11yProps(0)} />
              <Tab label="Fixed Readers" {...a11yProps(1)} />
              <Tab label="Handheld Readers" {...a11yProps(2)} />
              <Tab label="Reader Types" {...a11yProps(3)} />
            </Tabs>
          </Box>

          <CardContent>
            {loading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                <CircularProgress />
              </Box>
            ) : (
              <>
                <TabPanel value={tabValue} index={0}>
                  <Box sx={{ mb: 2, display: 'flex', justifyContent: 'flex-end' }}>
                    <Button
                      variant="contained"
                      color="primary"
                      startIcon={<AddIcon />}
                      onClick={() => handleAddReader('all')}
                    >
                      Add Reader
                    </Button>
                  </Box>
                  <ReaderList
                    readers={readers}
                    onEdit={handleEditReader}
                    onDelete={handleDeleteReader}
                    onAssignLocation={handleAssignLocation}
                  />
                </TabPanel>

                <TabPanel value={tabValue} index={1}>
                  <Box sx={{ mb: 2, display: 'flex', justifyContent: 'flex-end' }}>
                    <Button
                      variant="contained"
                      color="primary"
                      startIcon={<AddIcon />}
                      onClick={() => handleAddReader('fixed')}
                    >
                      Add Fixed Reader
                    </Button>
                  </Box>
                  <ReaderList
                    readers={Array.isArray(fixedReaders) ? fixedReaders.map(fr => {
                      // If reader_detail is available, use it
                      if (fr.reader_detail) {
                        return fr.reader_detail;
                      }
                      // Otherwise, fall back to the previous logic
                      return typeof fr.reader === 'string'
                        ? readers.find(r => r.id === fr.reader) || { id: fr.reader } as RFIDReader
                        : fr.reader;
                    }) : []}
                    onEdit={handleEditReader}
                    onDelete={handleDeleteReader}
                    onAssignLocation={handleAssignLocation}
                    readerType="fixed"
                  />
                </TabPanel>

                <TabPanel value={tabValue} index={2}>
                  <Box sx={{ mb: 2, display: 'flex', justifyContent: 'flex-end' }}>
                    <Button
                      variant="contained"
                      color="primary"
                      startIcon={<AddIcon />}
                      onClick={() => handleAddReader('handheld')}
                    >
                      Add Handheld Reader
                    </Button>
                  </Box>
                  <ReaderList
                    readers={Array.isArray(handheldReaders) ? handheldReaders.map(hr => {
                      // If reader_detail is available, use it (similar to fixed readers)
                      if (hr.reader_detail) {
                        return hr.reader_detail;
                      }
                      // Otherwise, fall back to the previous logic
                      return typeof hr.reader === 'string'
                        ? readers.find(r => r.id === hr.reader) || { id: hr.reader } as RFIDReader
                        : hr.reader;
                    }) : []}
                    onEdit={handleEditReader}
                    onDelete={handleDeleteReader}
                    onAssignLocation={handleAssignLocation}
                    readerType="handheld"
                  />
                </TabPanel>

                <TabPanel value={tabValue} index={3}>
                  <Box sx={{ mb: 2, display: 'flex', justifyContent: 'flex-end' }}>
                    <Button
                      variant="contained"
                      color="primary"
                      startIcon={<AddIcon />}
                      onClick={() => navigate('/rfid-management/add-reader-type')}
                    >
                      Add Reader Type
                    </Button>
                  </Box>
                  <ReaderTypeList />
                </TabPanel>
              </>
            )}
          </CardContent>
        </Card>
      </Box>
    </Container>
  );
};

export default RFIDManagementPage;