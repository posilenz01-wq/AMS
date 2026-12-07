// CompanySwitcher.tsx
import BusinessIcon from '@mui/icons-material/Business';
import KeyboardArrowDownIcon from '@mui/icons-material/KeyboardArrowDown';
import {
  Box,
  Button,
  CircularProgress,
  Menu,
  MenuItem,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useState } from 'react';
import { useGetAuth0MeQuery } from '../../../store/api/userApi';

interface CompanySwitcherProps {
  variant?: 'text' | 'outlined' | 'contained';
  size?: 'small' | 'medium' | 'large';
}

const CompanySwitcher: React.FC<CompanySwitcherProps> = ({
  variant = 'outlined',
  size = 'medium'
}) => {
  const {
    data: auth0MeData,
    isLoading,
    error
  } = useGetAuth0MeQuery();

  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const companyName = auth0MeData?.user?.company_details?.name || 'My Company';

  if (isLoading) {
    return (
      <Box display="flex" alignItems="center">
        <BusinessIcon fontSize="small" sx={{ mr: 1 }} />
        <CircularProgress size={16} sx={{ mr: 1 }} />
        <Typography variant="body2">Loading...</Typography>
      </Box>
    );
  }

  if (error) {
    return (
      <Box display="flex" alignItems="center">
        <BusinessIcon fontSize="small" sx={{ mr: 1 }} />
        <Typography variant="body2" color="error">
          Error loading company
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
      <Tooltip title="Company">
        <Button
          variant={variant}
          size={size}
          onClick={handleClick}
          endIcon={<KeyboardArrowDownIcon />}
          startIcon={<BusinessIcon />}
          disabled={isLoading}
        >
          {companyName}
        </Button>
      </Tooltip>

      <Menu anchorEl={anchorEl} open={open} onClose={handleClose}>
        <MenuItem disabled>
          <Typography>{companyName}</Typography>
        </MenuItem>
      </Menu>
    </Box>
  );
};

export default CompanySwitcher;
