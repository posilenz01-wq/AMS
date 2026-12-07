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

interface LocationsListProps {
  locations: Location[];
}

const LocationsList: React.FC<LocationsListProps> = ({ locations }) => {
  const navigate = useNavigate();

  const handleViewLocation = (locationId: string) => {
    navigate(`/locations/${locationId}`);
  };

  return (
    <div className="row_table_container">
      <Table sx={{ minWidth: 650 }} aria-label="locations table">
        <TableHead>
          <TableRow>
            <TableCell>Name</TableCell>
            <TableCell>Location Type</TableCell>
            <TableCell>Parent Location</TableCell>
            <TableCell></TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {locations?.map((location) => (
            <TableRow key={location.id}>
              <TableCell>{location.name}</TableCell>
              <TableCell>{location.location_type}</TableCell>
              <TableCell>{location.parent_location_detail?.name || '--'}</TableCell>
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

export default LocationsList;