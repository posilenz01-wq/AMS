import React from 'react';
import { Card, CardContent, CardActionArea, Typography, Box, Tooltip } from '@mui/material';
import {
  Assessment as AssessmentIcon,
  Delete as DeleteIcon,
  Sync as SyncIcon,
  Build as BuildIcon,
  AttachMoney as MoneyIcon,
  Inventory as InventoryIcon,
  MonetizationOn as MonetizationOnIcon,
  Schedule as ScheduleIcon,
  WrongLocation as WrongLocationIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';

interface ReportCategoryCardProps {
  id: string;
  name: string;
  description: string;
  icon: string;
}

const ReportCategoryCard: React.FC<ReportCategoryCardProps> = ({ id, name, description, icon }) => {
  const navigate = useNavigate();

  const handleClick = () => {
    // Map of report IDs to their corresponding routes
    const routeMap: Record<string, string> = {
      'report_asset_live': 'asset-live',
      'report_asset_transfer': 'asset-transfers',
      'report_asset_disposal': 'asset-disposals',
      'report_asset_utilization': 'asset-utilization',
      'report_asset_valuation': 'asset-valuation',
      'report_asset_tagging': 'asset-tagging',
      'report_asset_location_mismatch': 'asset-location-mismatch',
      'report_audit_asset_v1': 'audit-asset',
      'report_audit_request': 'audit-request',
      'report_activity_cost': 'activity-cost',
      'report_activity_sla': 'activity-sla',
      'report_reader_wise_asset': 'reader-wise-asset',
      'report_unregistered_asset_movement': 'unregistered-asset-movement'
    };
    
    if (routeMap[id]) {
      const route = `/reports/${routeMap[id]}`;
      navigate(route);
    }
  };

  // Map icon string to Material-UI icon component
  const getIconComponent = (iconName: string) => {
    switch (iconName) {
      case 'transfer':
        return <SyncIcon fontSize="large" color="primary" />;
      case 'delete':
        return <DeleteIcon fontSize="large" color="primary" />;
      case 'inventory':
        return <InventoryIcon fontSize="large" color="primary" />;
      case 'audit':
        return <AssessmentIcon fontSize="large" color="primary" />;
      case 'assignment':
        return <AssessmentIcon fontSize="large" color="primary" />;
      case 'maintenance':
        return <BuildIcon fontSize="large" color="primary" />;
      case 'finance':
        return <MoneyIcon fontSize="large" color="primary" />;
      case 'monetization_on':
        return <MonetizationOnIcon fontSize="large" color="primary" />;
      case 'schedule':
        return <ScheduleIcon fontSize="large" color="primary" />;
      case 'location_mismatch':
        return <WrongLocationIcon fontSize="large" color="primary" />;
      case 'assessment':
        return <AssessmentIcon fontSize="large" color="primary" />;
      default:
        return <AssessmentIcon fontSize="large" color="primary" />;
    }
  };

  return (
    <Tooltip title={!Object.keys({
      'report_asset_live': 1,
      'report_asset_transfer': 1,
      'report_asset_disposal': 1,
      'report_asset_utilization': 1,
      'report_asset_valuation': 1,
      'report_asset_tagging': 1,
      'report_asset_location_mismatch': 1,
      'report_audit_asset_v1': 1,
      'report_audit_request': 1,
      'report_activity_cost': 1,
      'report_activity_sla': 1,
      'report_reader_wise_asset': 1,
      'report_unregistered_asset_movement': 1
    }).includes(id) ? 'Coming Soon' : ''} arrow>
      <Card
        sx={{ 
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          transition: 'transform 0.3s, box-shadow 0.3s',
          '&:hover': {
            transform: 'translateY(-4px)',
            boxShadow: '0 8px 16px rgba(0, 0, 0, 0.1)',
          },
        }}
      >
        <CardActionArea
          onClick={handleClick}
          sx={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
            height: '100%',
            padding: 2,
          }}
        >
        <Box 
          sx={{ 
            display: 'flex', 
            alignItems: 'center', 
            width: '100%',
            marginBottom: 2,
          }}
        >
          <Box 
            sx={{ 
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor: 'rgba(25, 118, 210, 0.08)',
              borderRadius: '50%',
              padding: 1.5,
              marginRight: 2,
            }}
          >
            {getIconComponent(icon)}
          </Box>
          <Typography variant="h6" component="div">
            {name}
          </Typography>
        </Box>
        <CardContent sx={{ padding: 0, flex: 1 }}>
          <Typography variant="body2" color="text.secondary">
            {description}
          </Typography>
        </CardContent>
        </CardActionArea>
      </Card>
    </Tooltip>
  );
};

export default ReportCategoryCard;