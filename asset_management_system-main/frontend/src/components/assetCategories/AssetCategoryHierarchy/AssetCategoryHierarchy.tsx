import {
  ArrowBack as ArrowBackIcon,
  ExpandMore as ExpandMoreIcon
} from '@mui/icons-material';
import { RichTreeView } from '@mui/x-tree-view/RichTreeView';
import type { TreeViewBaseItem } from '@mui/x-tree-view/models';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  FormControlLabel,
  Grid,
  Paper,
  Switch,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { AssetCategoryHierarchyNode, Company } from '../../../types/asset.types';

// Define a type for our API response
interface AssetCategoryResponse {
  results?: AssetCategoryHierarchyNode[];
}

const AssetCategoryHierarchy: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const queryParams = new URLSearchParams(location.search);
  const companyId = queryParams.get('companyId');
  const rootCategoryId = queryParams.get('rootCategoryId');
  
  const [hierarchy, setHierarchy] = useState<AssetCategoryHierarchyNode[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<string | null>(companyId);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [includeInactive, setIncludeInactive] = useState<boolean>(false);
  const [expanded, setExpanded] = useState<string[]>([]);
  
  useEffect(() => {
    loadCompanies();
  }, []);
  
  useEffect(() => {
    if (selectedCompany) {
      loadAssetCategoryHierarchy();
    } else {
      setHierarchy([]);
      setLoading(false);
    }
  }, [selectedCompany, rootCategoryId, includeInactive]);
  
  const loadCompanies = async () => {
    try {
      const data = await assetService.getCompanies('', undefined, undefined, true);
      setCompanies(data);
      
      // If no company is selected and there's only one company, select it automatically
      if (!selectedCompany && data.length === 1) {
        setSelectedCompany(data[0].id);
      }
    } catch (err) {
      console.error('Error loading companies:', err);
    }
  };
  
  const loadAssetCategoryHierarchy = async () => {
    if (!selectedCompany) return;
    
    try {
      setLoading(true);
      setError(null);
      
      // Fetch the data
      let data: AssetCategoryHierarchyNode[] = [];
      try {
        const response = await assetService.getAssetCategoryHierarchy(
          selectedCompany,
          rootCategoryId || undefined,
          includeInactive
        );
        console.log('Asset Category Hierarchy Data:', response);
        
        // Validate the response
        if (!response) {
          console.error('No data received from API');
          setHierarchy([]);
          setLoading(false);
          return;
        }
        
        // Ensure data is an array
        if (Array.isArray(response)) {
          data = response;
        } else if (typeof response === 'object' && 'results' in response) {
          const typedResponse = response as AssetCategoryResponse;
          if (Array.isArray(typedResponse.results)) {
            data = typedResponse.results;
          }
        } else {
          console.error('Expected array but received:', typeof response, response);
          setHierarchy([]);
          setLoading(false);
          return;
        }
      } catch (apiError) {
        console.error('API Error:', apiError);
        throw new Error('Failed to fetch data from API');
      }
      
      // Set the hierarchy data
      setHierarchy(data);
      
      // Auto-expand the first level if there's data
      if (data.length > 0) {
        try {
          const firstLevelIds = data.map((category: AssetCategoryHierarchyNode) => category.id);
          setExpanded(firstLevelIds);
          
          // If rootCategoryId is specified, expand its children too
          if (rootCategoryId && data.length === 1 && data[0].children && Array.isArray(data[0].children)) {
            const childIds = data[0].children.map((child: AssetCategoryHierarchyNode) => child.id);
            setExpanded([...firstLevelIds, ...childIds]);
          }
        } catch (expandError) {
          console.error('Error setting expanded state:', expandError);
          // Continue even if expanding fails
        }
      }
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load asset category hierarchy');
      console.error('Error loading asset category hierarchy:', err);
    }
  };
  
  const handleToggleInactive = (event: React.ChangeEvent<HTMLInputElement>) => {
    setIncludeInactive(event.target.checked);
  };
  
  
  
  const handleBack = () => {
    navigate('/asset-categories');
  };
  
  const handleCompanyChange = (companyId: string) => {
    setSelectedCompany(companyId);
    
    // Update URL with new company ID
    const newParams = new URLSearchParams(location.search);
    newParams.set('companyId', companyId);
    if (rootCategoryId) {
      newParams.delete('rootCategoryId'); // Reset root category when company changes
    }
    navigate(`${location.pathname}?${newParams.toString()}`);
  };
  
  // Transform AssetCategoryHierarchyNode[] to TreeViewBaseItem[]
  const transformToTreeViewItems = (nodes: AssetCategoryHierarchyNode[]): TreeViewBaseItem[] => {
    if (!nodes || !Array.isArray(nodes) || nodes.length === 0) {
      return [];
    }
    
    return nodes.map((node) => {
      if (!node || typeof node !== 'object' || !node.id) {
        console.error('Invalid node:', node);
        return { id: 'invalid', label: 'Invalid Node' };
      }
      
      const item: TreeViewBaseItem = {
        id: node.id,
        label: node.name
      };
      
      if (node.children && Array.isArray(node.children) && node.children.length > 0) {
        item.children = transformToTreeViewItems(node.children);
      }
      
      return item;
    });
  };
  
  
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
              Back to Asset Categories
            </Button>
          </Grid>
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              Asset Category Hierarchy
            </Typography>
          </Grid>
          <Grid item>
            <FormControlLabel
              control={
                <Switch
                  checked={includeInactive}
                  onChange={handleToggleInactive}
                  color="primary"
                />
              }
              label="Include Inactive Categories"
            />
          </Grid>
        </Grid>
      </Box>
      
      <Card sx={{ mb: 4 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid>
              <Typography variant="subtitle1">Select Company:</Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mt: 1 }}>
                {companies.map((company) => (
                  <Button
                    key={company.id}
                    variant={selectedCompany === company.id ? "contained" : "outlined"}
                    color="primary"
                    onClick={() => handleCompanyChange(company.id)}
                    sx={{ mb: 1 }}
                  >
                    {company.name}
                  </Button>
                ))}
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
      
      {!selectedCompany ? (
        <Paper sx={{ p: 3, textAlign: 'center' }}>
          <Typography>Please select a company to view asset category hierarchy</Typography>
        </Paper>
      ) : loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      ) : error ? (
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error}</Typography>
        </Paper>
      ) : (
        <Card>
          <CardContent>
            {!hierarchy || hierarchy.length === 0 ? (
              <Box sx={{ textAlign: 'center', py: 2 }}>
                <Typography>No asset categories found</Typography>
                <Button
                  variant="outlined"
                  color="primary"
                  sx={{ mt: 2 }}
                  onClick={loadAssetCategoryHierarchy}
                >
                  Refresh Data
                </Button>
              </Box>
            ) : (
              <>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                  <Typography variant="subtitle2">
                    Found {hierarchy.length} top-level categories
                  </Typography>
                  <Button
                    variant="outlined"
                    size="small"
                    onClick={loadAssetCategoryHierarchy}
                    startIcon={<ExpandMoreIcon />}
                  >
                    Refresh
                  </Button>
                </Box>
                <Box sx={{ minHeight: 300, width: '100%' }}>
                  <RichTreeView
                    items={transformToTreeViewItems(hierarchy)}
                    expandedItems={expanded}
                    onExpandedItemsChange={(event, itemIds) => setExpanded(itemIds)}
                    sx={{
                      flexGrow: 1,
                      maxHeight: 'calc(100vh - 200px)',
                      overflow: 'auto',
                      '& .MuiTreeItem-root': {
                        my: 1
                      }
                    }}
                  />
                </Box>
              </>
            )}
          </CardContent>
        </Card>
      )}
    </Container>
  );
};

export default AssetCategoryHierarchy;