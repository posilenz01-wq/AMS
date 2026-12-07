import {
    ArrowBack as ArrowBackIcon,
    Edit as EditIcon,
    History as HistoryIcon
} from '@mui/icons-material';
import {
    Box,
    Button,
    Card,
    Chip,
    CircularProgress,
    Container,
    Divider,
    Grid,
    IconButton,
    Paper,
    Tab,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Tabs,
    Tooltip,
    Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { AssetCategory } from '../../../types/asset.types';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel = (props: TabPanelProps) => {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`category-tabpanel-${index}`}
      aria-labelledby={`category-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
};

const AssetCategoryDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const [category, setCategory] = useState<AssetCategory | null>(null);
  const [childCategories, setChildCategories] = useState<AssetCategory[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [tabValue, setTabValue] = useState<number>(0);
  
  useEffect(() => {
    if (id) {
      loadCategory(id);
      loadChildCategories(id);
    }
  }, [id]);
  
  const loadCategory = async (categoryId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getAssetCategoryById(categoryId);
      setCategory(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load asset category details');
      console.error('Error loading asset category:', err);
    }
  };
  
  const loadChildCategories = async (categoryId: string) => {
    try {
      if (!category) return;
      
      const data = await assetService.getAssetCategories(
        '',
        categoryId,
        undefined
      );
      setChildCategories(data);
    } catch (err) {
      console.error('Error loading child categories:', err);
    }
  };
  
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  const handleEdit = () => {
    navigate(`/asset-categories/${id}/edit`);
  };
  
  const handleViewHistory = () => {
    navigate(`/asset-categories/${id}/history`);
  };
  
  const handleViewHierarchy = () => {
    if (category) {
      navigate(`/asset-categories/hierarchy?companyId=${category.company}&rootCategoryId=${id}`);
    }
  };
  
  const handleViewChildCategory = (childId: string) => {
    navigate(`/asset-categories/${childId}`);
  };
  
  const handleBack = () => {
    navigate('/asset-categories');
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
  
  if (error || !category) {
    return (
      <Container maxWidth="lg">
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error || 'Asset category not found'}</Typography>
        </Paper>
        <Box sx={{ mt: 2 }}>
          <Button variant="outlined" onClick={handleBack}>
            Back to Asset Categories
          </Button>
        </Box>
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: 4, mb: 4 }}>
        <Grid container spacing={3} alignItems="center" justifyContent="space-between">
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              {category.name}
            </Typography>
            {category.company_detail && (
              <Chip 
                label={`Company: ${category.company_detail.name}`} 
                color="primary" 
                variant="outlined"
              />
            )}
          </Grid>
          <Grid item>
            <Button
              variant="outlined"
              color="info"
              onClick={handleViewHistory}
              sx={{ mr: 1 }}
            >
              View History
            </Button>
            <Button
              variant="contained"
              color="primary"
              startIcon={<EditIcon />}
              onClick={handleEdit}
            >
              Edit
            </Button>
          </Grid>
        </Grid>
      </Box>
      
      <Card sx={{ mb: 4 }}>
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange} aria-label="category tabs">
            <Tab label="Details" id="category-tab-0" aria-controls="category-tabpanel-0" />
            <Tab 
              label={`Child Categories (${childCategories.length})`} 
              id="category-tab-1" 
              aria-controls="category-tabpanel-1" 
            />
          </Tabs>
        </Box>
        
        <TabPanel value={tabValue} index={0}>
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <Typography variant="h6" gutterBottom>
                Basic Information
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Description
                </Typography>
                <Typography variant="body1">
                  {category.description || 'No description provided'}
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Company
                </Typography>
                <Typography variant="body1">
                  {category.company_detail?.name || 'Not specified'}
                </Typography>
              </Box>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Typography variant="h6" gutterBottom>
                Hierarchy Information
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Parent Category
                </Typography>
                <Typography variant="body1">
                  {category.parent_category_detail?.name || 'Top-Level Category (No Parent)'}
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Child Categories
                </Typography>
                <Typography variant="body1">
                  {category.child_count ? `${category.child_count} child categories` : 'No child categories'}
                </Typography>
                {category.child_count && category.child_count > 0 && (
                  <Button
                    variant="text"
                    color="primary"
                    onClick={handleViewHierarchy}
                    size="small"
                    sx={{ mt: 1 }}
                  >
                    View in Hierarchy
                  </Button>
                )}
              </Box>
            </Grid>
            
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" gutterBottom>
                Audit Information
              </Typography>
              <Grid container spacing={3}>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Created At
                    </Typography>
                    <Typography variant="body1">
                      {category.created_at ? new Date(category.created_at).toLocaleString() : 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid item xs={12} sm={6}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                      Last Updated
                    </Typography>
                    <Typography variant="body1">
                      {category.updated_at ? new Date(category.updated_at).toLocaleString() : 'Unknown'}
                    </Typography>
                  </Box>
                </Grid>
              </Grid>
            </Grid>
          </Grid>
        </TabPanel>
        
        <TabPanel value={tabValue} index={1}>
          {childCategories.length === 0 ? (
            <Typography>No child categories found</Typography>
          ) : (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Description</TableCell>
                    <TableCell>Child Categories</TableCell>
                    <TableCell align="right">Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {childCategories.map((child) => (
                    <TableRow key={child.id}>
                      <TableCell>{child.name}</TableCell>
                      <TableCell>{child.description || '-'}</TableCell>
                      <TableCell>{child.child_count || 0}</TableCell>
                      <TableCell align="right">
                        <Tooltip title="View Details">
                          <IconButton
                            color="primary"
                            onClick={() => handleViewChildCategory(child.id)}
                          >
                            <EditIcon />
                          </IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </TabPanel>
      </Card>
      
      <Box sx={{ mt: 2, mb: 4 }}>
        <Button variant="outlined" startIcon={<ArrowBackIcon />} onClick={handleBack}>
          Back to Asset Categories
        </Button>
      </Box>
    </Container>
  );
};

export default AssetCategoryDetail;