import React from 'react';
import { Box, Typography, List, ListItem, ListItemText, useTheme } from '@mui/material';
import { Link } from 'react-router-dom';
import { 
  TableChart as TableChartIcon,
  LocationOn as LocationOnIcon,
  Business as BusinessIcon,
  Category as CategoryIcon,
  Place as PlaceIcon
} from '@mui/icons-material';
import { BulkUploadSidebarProps } from './types';
import styles from './bulk-upload.module.scss';

/**
 * Sidebar component for Bulk Upload functionality
 * Displays a list of bulk upload menu items
 */
const BulkUploadSidebar: React.FC<BulkUploadSidebarProps> = ({
  menuItems,
  onMenuItemClick,
  className = '',
}) => {
  // Map menu item IDs to their respective icons
  const getIconForMenuItem = (id: string) => {
    switch (id) {
      case 'assets':
        return <TableChartIcon fontSize="small" />;
      case 'locations':
        return <LocationOnIcon fontSize="small" />;
      case 'departments':
        return <BusinessIcon fontSize="small" />;
      case 'categories':
        return <CategoryIcon fontSize="small" />;
      case 'sites':
        return <PlaceIcon fontSize="small" />;
      default:
        return <TableChartIcon fontSize="small" />;
    }
  };
  const theme = useTheme();

  return (
    <Box className={`${styles.sidebar} ${className}`}>
      <Typography variant="h6" className={styles.sidebarTitle}>
        Bulk Upload
      </Typography>
      
      <List className={styles.sidebarMenu}>
        {menuItems.map((item) => (
          <ListItem key={item.id} className={styles.sidebarMenuItem} disablePadding>
            <Link
              to={item.path}
              className={item.active ? styles.active : ''}
              onClick={() => onMenuItemClick(item)}
            >
              <Box sx={{ 
                display: 'flex', 
                alignItems: 'center', 
                color: item.active ? theme.palette.primary.main : 'inherit',
                mr: 1.5
              }}>
                {getIconForMenuItem(item.id)}
              </Box>
              <ListItemText 
                primary={item.name} 
                primaryTypographyProps={{ 
                  fontSize: 14,
                  fontWeight: item.active ? 500 : 400
                }}
              />
            </Link>
          </ListItem>
        ))}
      </List>
    </Box>
  );
};

export default BulkUploadSidebar;