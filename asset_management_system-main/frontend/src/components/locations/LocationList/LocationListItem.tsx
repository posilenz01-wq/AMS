import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import VisibilityIcon from '@mui/icons-material/Visibility';
import {
    IconButton,
    TableCell,
    TableRow,
    Tooltip
} from '@mui/material';
import React from 'react';
import { Location } from '../../../types/location';
import LocationStatusChip from '../LocationStatusChip/LocationStatusChip';

interface LocationListItemProps {
  location: Location;
  onEdit: (id: string) => void;
  onDelete: (id: string) => void;
  onView: (id: string) => void;
}

/**
 * Component to display a single location in the location list table
 */
const LocationListItem: React.FC<LocationListItemProps> = ({
  location,
  onEdit,
  onDelete,
  onView
}) => {
  return (
    <TableRow hover>
      <TableCell>{location.name}</TableCell>
      <TableCell>{location.site_detail?.name || '-'}</TableCell>
      <TableCell>{location.location_type}</TableCell>
      <TableCell>
        {location.parent_location_detail?.name || '-'}
      </TableCell>
      <TableCell align="right">
        <Tooltip title="View Details">
          <IconButton 
            size="small" 
            onClick={() => onView(location.id)}
            aria-label="view"
          >
            <VisibilityIcon fontSize="small" />
          </IconButton>
        </Tooltip>
        <Tooltip title="Edit">
          <IconButton 
            size="small" 
            onClick={() => onEdit(location.id)}
            aria-label="edit"
            disabled={location.pending_workflow_approval}
          >
            <EditIcon fontSize="small" />
          </IconButton>
        </Tooltip>
        <Tooltip title="Delete">
          <IconButton 
            size="small" 
            onClick={() => onDelete(location.id)}
            aria-label="delete"
            disabled={location.pending_workflow_approval}
          >
            <DeleteIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </TableCell>
    </TableRow>
  );
};

export default LocationListItem;