import React from 'react';
import { Box, Typography, LinearProgress } from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import { ValidationResult } from '../../services/invitationService';

interface PasswordStrengthIndicatorProps {
  validationResult: ValidationResult;
}

const PasswordStrengthIndicator: React.FC<PasswordStrengthIndicatorProps> = ({ validationResult }) => {
  // Calculate strength percentage based on passed validations
  const calculateStrength = (): number => {
    const { length, uppercase, lowercase, number, special } = validationResult;
    const validCount = [length, uppercase, lowercase, number, special].filter(Boolean).length;
    return (validCount / 5) * 100;
  };

  // Get color based on strength
  const getStrengthColor = (strength: number): string => {
    if (strength < 40) return '#f44336'; // weak - red
    if (strength < 80) return '#ff9800'; // medium - orange
    return '#4caf50'; // strong - green
  };

  // Get strength label
  const getStrengthLabel = (strength: number): string => {
    if (strength < 40) return 'Weak';
    if (strength < 80) return 'Medium';
    return 'Strong';
  };

  const strength = calculateStrength();
  const color = getStrengthColor(strength);
  const label = getStrengthLabel(strength);

  return (
    <Box sx={{ mt: 2, mb: 3 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
        <Typography variant="body2" sx={{ mr: 1 }}>
          Password Strength:
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: 'bold', color }}>
          {label}
        </Typography>
      </Box>
      
      <LinearProgress 
        variant="determinate" 
        value={strength} 
        sx={{ 
          height: 8, 
          borderRadius: 4,
          mb: 2,
          '& .MuiLinearProgress-bar': {
            backgroundColor: color
          }
        }} 
      />
      
      <Typography variant="body2" sx={{ mb: 1 }}>
        Password must contain:
      </Typography>
      
      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          {validationResult.length ? (
            <CheckCircleIcon fontSize="small" color="success" sx={{ mr: 1 }} />
          ) : (
            <CancelIcon fontSize="small" color="error" sx={{ mr: 1 }} />
          )}
          <Typography variant="body2">At least 8 characters</Typography>
        </Box>
        
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          {validationResult.uppercase ? (
            <CheckCircleIcon fontSize="small" color="success" sx={{ mr: 1 }} />
          ) : (
            <CancelIcon fontSize="small" color="error" sx={{ mr: 1 }} />
          )}
          <Typography variant="body2">Uppercase letter</Typography>
        </Box>
        
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          {validationResult.lowercase ? (
            <CheckCircleIcon fontSize="small" color="success" sx={{ mr: 1 }} />
          ) : (
            <CancelIcon fontSize="small" color="error" sx={{ mr: 1 }} />
          )}
          <Typography variant="body2">Lowercase letter</Typography>
        </Box>
        
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          {validationResult.number ? (
            <CheckCircleIcon fontSize="small" color="success" sx={{ mr: 1 }} />
          ) : (
            <CancelIcon fontSize="small" color="error" sx={{ mr: 1 }} />
          )}
          <Typography variant="body2">Number</Typography>
        </Box>
        
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          {validationResult.special ? (
            <CheckCircleIcon fontSize="small" color="success" sx={{ mr: 1 }} />
          ) : (
            <CancelIcon fontSize="small" color="error" sx={{ mr: 1 }} />
          )}
          <Typography variant="body2">Special character</Typography>
        </Box>
      </Box>
    </Box>
  );
};

export default PasswordStrengthIndicator;