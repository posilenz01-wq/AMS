import React from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  IconButton,
  Tooltip,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import Images from '@/assets/Images';
import { Location } from '../../types/asset.types';

interface ChildLocationsListProps {
  locations: Location[];
}

const ChildLocationsList: React.FC<ChildLocationsListProps> = ({ locations }) => {
  const navigate = useNavigate();

  const handleViewLocation = (locationId: string) => {
    navigate(`/locations/${locationId}`);
  };

  return (
    <div className="row_table_container">
      <Table sx={{ minWidth: 650 }} aria-label="child locations table">
        <TableHead>
          <TableRow>
            <TableCell>Name</TableCell>
            <TableCell>Location Type</TableCell>
            <TableCell>Child Locations</TableCell>
            <TableCell></TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {locations.map((location) => (
            <TableRow key={location.id}>
              <TableCell>{location.name}</TableCell>
              <TableCell>{location.location_type}</TableCell>
              <TableCell>{location.child_count || 0}</TableCell>
              <TableCell width="130">
                <Tooltip title="View Details">
                  <IconButton color="primary" size="small" onClick={() => handleViewLocation(location.id)}>
                    <img src={Images.VIEW} alt="View" width="22" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Edit">
                  <IconButton color="secondary" size="small" onClick={() => navigate(`/locations/${location.id}/edit`)}>
                    <img src={Images.EDIT} alt="Edit" width="20" />
                  </IconButton>
                </Tooltip>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

export default ChildLocationsList;