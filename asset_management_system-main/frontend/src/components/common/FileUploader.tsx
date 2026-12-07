import React, { useRef, useState } from 'react';
import {
  Box,
  Button,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Paper,
  Alert,
  styled
} from '@mui/material';
import { Delete as DeleteIcon, CloudUpload as CloudUploadIcon } from '@mui/icons-material';

interface FileUploaderProps {
  files: File[];
  onChange: (files: File[]) => void;
  multiple?: boolean;
  accept?: string;
  disabled?: boolean;
  maxSize?: number; // in bytes
}

const VisuallyHiddenInput = styled('input')({
  clip: 'rect(0 0 0 0)',
  clipPath: 'inset(50%)',
  height: 1,
  overflow: 'hidden',
  position: 'absolute',
  bottom: 0,
  left: 0,
  whiteSpace: 'nowrap',
  width: 1,
});

const FileUploader: React.FC<FileUploaderProps> = ({
  files = [],
  onChange,
  multiple = false,
  accept = '*',
  disabled = false,
  maxSize = 10 * 1024 * 1024 // 10MB default
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = event.target.files;
    if (!fileList) return;

    setError(null);
    const newFiles: File[] = [];

    for (let i = 0; i < fileList.length; i++) {
      const file = fileList[i];
      
      // Check file size
      if (file.size > maxSize) {
        setError(`File "${file.name}" exceeds the maximum size of ${formatFileSize(maxSize)}`);
        continue;
      }
      
      newFiles.push(file);
    }

    if (multiple) {
      onChange([...files, ...newFiles]);
    } else {
      onChange(newFiles.length > 0 ? [newFiles[0]] : []);
    }

    // Reset the input value to allow selecting the same file again
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleRemoveFile = (index: number) => {
    const updatedFiles = [...files];
    updatedFiles.splice(index, 1);
    onChange(updatedFiles);
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <Box sx={{ width: '100%' }}>
      <Box sx={{ 
        display: 'flex', 
        flexDirection: { xs: 'column', sm: 'row' }, 
        alignItems: { xs: 'flex-start', sm: 'center' },
        gap: 2,
        mb: 2 
      }}>
        <Button
          component="label"
          variant="outlined"
          startIcon={<CloudUploadIcon />}
          disabled={disabled}
          sx={{ minWidth: { xs: '100%', sm: 'auto' } }}
        >
          {multiple ? 'Add Files' : 'Select File'}
          <VisuallyHiddenInput 
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            multiple={multiple}
            accept={accept}
            disabled={disabled}
          />
        </Button>
        <Typography variant="body2" color="text.secondary">
          {multiple ? 'You can select multiple files' : 'Only one file can be selected'}
        </Typography>
      </Box>
      
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      
      {files.length > 0 && (
        <Paper variant="outlined" sx={{ mt: 2 }}>
          <List sx={{ width: '100%' }}>
            {files.map((file, index) => (
              <ListItem
                key={`${file.name}-${index}`}
                divider={index < files.length - 1}
                sx={{ 
                  flexDirection: { xs: 'column', sm: 'row' },
                  alignItems: { xs: 'flex-start', sm: 'center' },
                  py: 1
                }}
              >
                <ListItemText
                  primary={file.name}
                  secondary={`${formatFileSize(file.size)} | ${file.type || 'Unknown type'}`}
                  sx={{ mb: { xs: 1, sm: 0 } }}
                />
                {!disabled && (
                  <ListItemSecondaryAction sx={{ position: { xs: 'relative', sm: 'absolute' }, right: { xs: 0, sm: 16 } }}>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => handleRemoveFile(index)}
                      color="error"
                      size="small"
                    >
                      <DeleteIcon />
                    </IconButton>
                  </ListItemSecondaryAction>
                )}
              </ListItem>
            ))}
          </List>
        </Paper>
      )}
    </Box>
  );
};

export default FileUploader;