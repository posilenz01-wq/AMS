import React from 'react';
import {
  Alert,
  AlertTitle,
  Box,
  Collapse,
  IconButton,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Typography,
} from '@mui/material';
import {
  Error as ErrorIcon,
  Warning as WarningIcon,
  Info as InfoIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
} from '@mui/icons-material';
import { ValidationError, ValidationWarning } from '../../services/transferValidationService';

export type ValidationMessageType = 'error' | 'warning' | 'info';

export interface ValidationMessage {
  type: ValidationMessageType;
  code: string;
  message: string;
  field?: string;
  asset_id?: string;
  suggestion?: string;
}

interface ValidationErrorDisplayProps {
  title?: string;
  errors?: ValidationError[];
  warnings?: ValidationWarning[];
  infoMessages?: ValidationMessage[];
  collapsible?: boolean;
  defaultExpanded?: boolean;
  showIcon?: boolean;
}

const ValidationErrorDisplay: React.FC<ValidationErrorDisplayProps> = ({
  title,
  errors = [],
  warnings = [],
  infoMessages = [],
  collapsible = true,
  defaultExpanded = true,
  showIcon = true,
}) => {
  const [expanded, setExpanded] = React.useState(defaultExpanded);

  const toggleExpanded = () => {
    setExpanded(!expanded);
  };

  // Convert errors and warnings to ValidationMessage format
  const errorMessages: ValidationMessage[] = errors.map(error => ({
    type: 'error',
    code: error.code,
    message: error.message,
    field: error.field,
    asset_id: error.asset_id,
  }));

  const warningMessages: ValidationMessage[] = warnings.map(warning => ({
    type: 'warning',
    code: warning.code,
    message: warning.message,
    field: warning.field,
    asset_id: warning.asset_id,
    suggestion: warning.suggestion,
  }));

  // Combine all messages
  const allMessages = [...errorMessages, ...warningMessages, ...infoMessages];

  if (allMessages.length === 0) {
    return null;
  }

  const getIconForType = (type: ValidationMessageType) => {
    switch (type) {
      case 'error':
        return <ErrorIcon color="error" />;
      case 'warning':
        return <WarningIcon color="warning" />;
      case 'info':
        return <InfoIcon color="info" />;
      default:
        return <InfoIcon color="info" />;
    }
  };

  const getSeverity = (type: ValidationMessageType): 'error' | 'warning' | 'info' | 'success' => {
    switch (type) {
      case 'error':
        return 'error';
      case 'warning':
        return 'warning';
      case 'info':
        return 'info';
      default:
        return 'info';
    }
  };

  // Get the highest severity for the alert
  const getHighestSeverity = (): 'error' | 'warning' | 'info' | 'success' => {
    if (errorMessages.length > 0) return 'error';
    if (warningMessages.length > 0) return 'warning';
    return 'info';
  };

  return (
    <Alert 
      severity={getHighestSeverity()} 
      sx={{ mb: 2 }}
      action={
        collapsible ? (
          <IconButton
            aria-label={expanded ? 'collapse' : 'expand'}
            color="inherit"
            size="small"
            onClick={toggleExpanded}
          >
            {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </IconButton>
        ) : undefined
      }
    >
      {title && <AlertTitle>{title}</AlertTitle>}
      
      <Collapse in={expanded}>
        <List dense disablePadding>
          {allMessages.map((message, index) => (
            <ListItem key={`${message.type}-${message.code}-${index}`} disableGutters>
              {showIcon && (
                <ListItemIcon sx={{ minWidth: 36 }}>
                  {getIconForType(message.type)}
                </ListItemIcon>
              )}
              <ListItemText
                primary={
                  <Typography variant="body2" component="span">
                    {message.message}
                  </Typography>
                }
                secondary={
                  message.suggestion ? (
                    <Typography variant="caption" color="text.secondary">
                      Suggestion: {message.suggestion}
                    </Typography>
                  ) : null
                }
              />
            </ListItem>
          ))}
        </List>
      </Collapse>
    </Alert>
  );
};

export default ValidationErrorDisplay;