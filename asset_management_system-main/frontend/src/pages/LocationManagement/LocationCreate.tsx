import { Box, Container, Typography } from '@mui/material';
import React from 'react';
import LocationForm from '../../components/locations/LocationForm';

const LocationCreate: React.FC = () => {
  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
         Create Location
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          <LocationForm />
        </div>
      </div>
    </div>
  );
};

export default LocationCreate;