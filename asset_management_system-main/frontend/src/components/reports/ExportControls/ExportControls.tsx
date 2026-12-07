import React, { useState } from 'react';
import { 
  Button, 
  Menu, 
  MenuItem, 
  ListItemIcon, 
  ListItemText,
  CircularProgress
} from '@mui/material';
import {
  FileDownload as FileDownloadIcon,
  Description as CsvIcon,
  TableChart as ExcelIcon,
  PictureAsPdf as PdfIcon,
  KeyboardArrowDown as ArrowDownIcon
} from '@mui/icons-material';
import reportService from '@/services/reportService';

interface ExportControlsProps {
  reportType: string;
  filters?: {
    start_date: string;
    end_date: string;
    location_id?: string;
    department_id?: string;
    time_period?: string;
  };
}

const ExportControls: React.FC<ExportControlsProps> = ({ reportType, filters }) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [isExporting, setIsExporting] = useState(false);
  const open = Boolean(anchorEl);

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleExport = async (format: string) => {
    try {
      setIsExporting(true);
      await reportService.exportReport(reportType, format, filters);
      setIsExporting(false);
      handleClose();
    } catch (error) {
      console.error(`Error exporting report as ${format}:`, error);
      setIsExporting(false);
      handleClose();
    }
  };

  return (
    <>
      <Button
        variant="outlined"
        color="primary"
        startIcon={isExporting ? <CircularProgress size={20} /> : <FileDownloadIcon />}
        endIcon={<ArrowDownIcon />}
        onClick={handleClick}
        disabled={isExporting}
        size="small"
      >
        Export
      </Button>
      <Menu
        id="export-menu"
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        MenuListProps={{
          'aria-labelledby': 'export-button',
        }}
      >
        <MenuItem onClick={() => handleExport('csv')}>
          <ListItemIcon>
            <CsvIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>CSV</ListItemText>
        </MenuItem>
        <MenuItem onClick={() => handleExport('excel')}>
          <ListItemIcon>
            <ExcelIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Excel</ListItemText>
        </MenuItem>
        <MenuItem onClick={() => handleExport('pdf')}>
          <ListItemIcon>
            <PdfIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>PDF</ListItemText>
        </MenuItem>
      </Menu>
    </>
  );
};

export default ExportControls;