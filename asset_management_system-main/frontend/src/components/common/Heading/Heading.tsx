import { Typography, TypographyProps } from '@mui/material';
import React from 'react';

export interface HeadingProps extends Omit<TypographyProps, 'variant'> {
  level?: 1 | 2 | 3 | 4 | 5 | 6;
}

const Heading: React.FC<HeadingProps> = ({ 
  level = 1, 
  children, 
  ...props 
}) => {
  const variant = `h${level}` as 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6';
  
  return (
    <Typography variant={variant} component={`h${level}`} {...props}>
      {children}
    </Typography>
  );
};

export default Heading;