import React from 'react';
import { Box, Typography } from '@mui/material';

interface InfrastructureConfigDisplayProps {
  configData: Record<string, any>;
  schema?: {
    properties?: Record<string, {
      type: string;
      title: string;
      enum?: any[];
      default?: any;
    }>;
  };
  resourceName: string;
}

const InfrastructureConfigDisplay: React.FC<InfrastructureConfigDisplayProps> = ({ 
  configData, 
  schema,
  resourceName
}) => {
  if (!configData || !schema) {
    return <div className="empty_state">No configuration data available</div>;
  }

  return (
    <Box>
      <Typography variant="h5" sx={{ textTransform: "capitalize" }}>
        {resourceName} Configuration
      </Typography>
      <div className="d_flex wrap">
        {Object.entries(configData).map(([key, value]) => {
          const fieldSchema = schema?.properties && schema.properties[key];
          if (!fieldSchema) return null;
          
          return (
            <div className="col_50 mt_10 mb_10" key={key}>
              <label className="label">{fieldSchema.title || key}</label>
              <h5 className="body1">
                {renderFieldValue(value, fieldSchema.type)}
              </h5>
            </div>
          );
        })}
      </div>
      <div className="border_bottom"></div>
    </Box>
  );
};

const renderFieldValue = (value: any, type: string) => {
  if (value === undefined || value === null) {
    return '--';
  }
  
  switch (type) {
    case 'boolean':
      return value ? 'Yes' : 'No';
    case 'list':
      return value.toString();
    case 'integer':
      return value.toString();
    default:
      return value.toString();
  }
};

export default InfrastructureConfigDisplay;