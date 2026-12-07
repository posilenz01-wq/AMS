import { Box, CircularProgress } from '@mui/material';
import React from 'react';
import { useParams } from 'react-router-dom';
import LocationForm from '../../components/locations/LocationForm';
import { useGetLocationByIdQuery } from '../../store/api/locationApi';

const LocationEdit: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { data: location, isLoading } = useGetLocationByIdQuery(id || '', {
    skip: !id
  });

  if (isLoading) {
    return (
      <div className='appWrapper'>
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        Edit Location
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          {location && (
            <LocationForm
              isEdit
              locationId={id}
              initialData={location}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default LocationEdit;