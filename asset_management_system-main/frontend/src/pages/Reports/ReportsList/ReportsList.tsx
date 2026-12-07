import React, { useState, useEffect } from 'react';
import {
  Container,
  Typography,
  Box,
  Paper,
  Divider,
  CircularProgress,
  Alert
} from '@mui/material';
import { styled } from '@mui/material/styles';

// Create a styled div for the grid items
const GridItem = styled('div')(({ theme }) => ({
  width: '100%',
  padding: theme.spacing(1),
  [theme.breakpoints.up('sm')]: {
    width: '50%',
  },
  [theme.breakpoints.up('md')]: {
    width: '33.333%',
  },
}));
import ReportCategoryCard from '@/components/reports/ReportCategoryCard';
import reportService from '@/services/reportService';

// Define the ReportCategory type
export interface ReportCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  icon?: string;
  count?: number;
}

const ReportsList: React.FC = () => {
  const [categories, setCategories] = useState<ReportCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchReportCategories = async () => {
      try {
        setLoading(true);
        // Fetch categories from API or use hardcoded ones if API fails
        try {
          const data = await reportService.getReportCategories();
          setCategories(data);
        } catch (apiErr) {
          console.error('Error fetching report categories from API:', apiErr);
          // Fallback to hardcoded categories
          setCategories([
            {
              id: 'report_asset_live',
              name: 'Asset Live Report',
              slug: 'asset-live',
              description: 'Reports showing all live assets in the system with detailed information',
              icon: 'inventory'
            },
            {
              id: 'report_asset_transfer',
              name: 'Asset Transfer Report',
              slug: 'asset-transfers',
              description: 'Reports related to asset transfers between locations, departments, and users',
              icon: 'transfer'
            },
            {
              id: 'report_asset_disposal',
              name: 'Asset Disposal Report',
              slug: 'asset-disposals',
              description: 'Reports related to asset disposals and write-offs',
              icon: 'delete'
            },
            {
              id: 'report_asset_utilization',
              name: 'Asset Utilization Report',
              slug: 'asset-utilization',
              description: 'Report showing asset utilization metrics based on status history',
              icon: 'assessment'
            },
            {
              id: 'report_asset_valuation',
              name: 'Asset Valuation Report',
              slug: 'asset-valuation',
              description: 'Report showing asset valuation and depreciation details',
              icon: 'monetization_on'
            },
            {
              id: 'report_asset_tagging',
              name: 'Asset Tagging Report',
              slug: 'asset-tagging',
              description: 'Report showing asset tagging details including RFID EPC IDs',
              icon: 'assessment'
            },
            {
              id: 'report_asset_location_mismatch',
              name: 'Asset Location Mismatch Report',
              slug: 'asset-location-mismatch',
              description: 'Report showing assets scanned at a location that does not match their expected location',
              icon: 'location_mismatch'
            },
            {
              id: 'report_audit_asset_v1',
              name: 'Audit Asset Report',
              slug: 'audit-asset',
              description: 'Report showing all assets under audit requests including extra assets captured during audit',
              icon: 'assignment'
            },
            {
              id: 'report_audit_request',
              name: 'Audit Request Report',
              slug: 'audit-request',
              description: 'Report showing all audit requests and their statuses',
              icon: 'assignment'
            },
            {
              id: 'report_activity_cost',
              name: 'Activity Cost Report',
              slug: 'activity-cost',
              description: 'Report showing costs incurred at activity level with schedule and asset details',
              icon: 'monetization_on'
            },
            {
              id: 'report_activity_sla',
              name: 'Activity SLA Compliance Report',
              slug: 'activity-sla',
              description: 'Report showing SLA compliance for activities based on scheduled end dates and execution dates',
              icon: 'schedule'
            },
            {
              id: 'report_reader_wise_asset',
              name: 'Reader-wise Asset Report - Entry and Exit',
              slug: 'reader-wise-asset',
              description: 'Report showing all vehicles and assets scanned by each Entry/Exit reader',
              icon: 'assessment'
            }
          ]);
        }
        setError(null);
      } catch (err) {
        console.error('Error setting up report categories:', err);
        setError('Failed to load report categories. Please try again later.');
      } finally {
        setLoading(false);
      }
    };

    fetchReportCategories();
  }, []);

  // Navigation is handled by ReportCategoryCard component

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 8 }}>
      <Paper elevation={0} sx={{ p: 3, borderRadius: 2 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Reports
        </Typography>
        <Typography variant="body1" color="text.secondary" paragraph>
          Access and generate reports across different categories to gain insights into your asset management operations.
        </Typography>
        <Divider sx={{ my: 3 }} />

        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Alert severity="error" sx={{ my: 2 }}>
            {error}
          </Alert>
        ) : categories.length === 0 ? (
          <Alert severity="info" sx={{ my: 2 }}>
            No report categories available.
          </Alert>
        ) : (
          <Box sx={{ display: 'flex', flexWrap: 'wrap', margin: -1 }}>
            {categories.map((category) => (
              <GridItem key={category.id}>
                <ReportCategoryCard
                  id={category.id}
                  name={category.name}
                  description={category.description}
                  icon={category.icon || 'default'}
                />
              </GridItem>
            ))}
          </Box>
        )}
      </Paper>
    </Container>
  );
};

export default ReportsList;