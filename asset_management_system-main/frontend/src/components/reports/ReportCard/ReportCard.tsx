import React, { useState } from 'react';
import { 
  Card, 
  CardContent, 
  CardHeader, 
  Typography, 
  Box, 
  IconButton, 
  Menu, 
  MenuItem, 
  Divider,
  CircularProgress
} from '@mui/material';
import { 
  MoreVert as MoreVertIcon,
  Refresh as RefreshIcon,
  FileDownload as FileDownloadIcon
} from '@mui/icons-material';
import reportService from '@/services/reportService';

interface ReportCardProps {
  reportType: string;
  title: string;
  description: string;
  data: Record<string, unknown>[];
  chartType: string;
  timestamp: string;
  filters?: {
    start_date: string;
    end_date: string;
    location_id?: string;
    department_id?: string;
    time_period?: string;
  };
  onRefresh?: () => void;
  children?: React.ReactNode;
}

const ReportCard: React.FC<ReportCardProps> = ({
  reportType,
  title,
  description,
  // data and chartType are passed but not directly used in this component
  // they are passed to children components
  timestamp,
  filters,
  onRefresh,
  children
}) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [isExporting, setIsExporting] = useState(false);
  const open = Boolean(anchorEl);

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleRefresh = () => {
    if (onRefresh) {
      onRefresh();
    }
    handleClose();
  };

  const handleExport = async (export_format: string) => {
    try {
      setIsExporting(true);
      await reportService.exportReport(reportType, export_format, filters);
      setIsExporting(false);
      handleClose();
    } catch (error) {
      console.error(`Error exporting report as ${export_format}:`, error);
      setIsExporting(false);
      handleClose();
    }
  };

  // Format timestamp to a readable date and time
  const formattedTimestamp = new Date(timestamp).toLocaleString();

  return (
    <Card 
      sx={{ 
        height: '100%', 
        display: 'flex', 
        flexDirection: 'column',
        boxShadow: '0 4px 8px rgba(0, 0, 0, 0.1)',
      }}
    >
      <CardHeader
        title={title}
        action={
          <>
            {isExporting ? (
              <CircularProgress size={24} />
            ) : (
              <IconButton aria-label="settings" onClick={handleClick}>
                <MoreVertIcon />
              </IconButton>
            )}
            <Menu
              id="report-menu"
              anchorEl={anchorEl}
              open={open}
              onClose={handleClose}
              MenuListProps={{
                'aria-labelledby': 'report-menu-button',
              }}
            >
              <MenuItem onClick={handleRefresh}>
                <RefreshIcon fontSize="small" sx={{ mr: 1 }} />
                Refresh
              </MenuItem>
              <Divider />
              {/*<MenuItem onClick={() => handleExport('csv')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as CSV
              </MenuItem>*/}
              <MenuItem onClick={() => handleExport('excel')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as Excel
              </MenuItem>
              <MenuItem onClick={() => handleExport('pdf')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as PDF
              </MenuItem>
            </Menu>
          </>
        }
        subheader={description}
        sx={{ 
          pb: 0,
          '& .MuiCardHeader-title': {
            fontSize: '1.1rem',
            fontWeight: 500,
          },
          '& .MuiCardHeader-subheader': {
            fontSize: '0.85rem',
          },
        }}
      />
      <CardContent sx={{ flex: 1, pt: 1 }}>
        {children}
      </CardContent>
      <Box 
        sx={{ 
          display: 'flex', 
          justifyContent: 'flex-end', 
          alignItems: 'center',
          p: 1,
          backgroundColor: 'rgba(0, 0, 0, 0.02)',
          borderTop: '1px solid rgba(0, 0, 0, 0.05)',
        }}
      >
        <Typography variant="caption" color="text.secondary">
          Last updated: {formattedTimestamp}
        </Typography>
      </Box>
    </Card>
  );
};

export default ReportCard;