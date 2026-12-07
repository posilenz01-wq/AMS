import React, { useState, useCallback } from 'react';
import {
  Box,
  Typography,
  Button,
  Paper,
  LinearProgress,
  IconButton,
  Chip,
  Alert
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Close as CloseIcon
} from '@mui/icons-material';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { uploadBulkFile } from './api';
import { BulkAction } from './types';
import { getErrorMessage } from '@/utils/errorUtils';
import styles from './bulk-upload.module.scss';

interface BulkUploadFilePageProps {
  apiEndpoint: string;
  onCancel?: () => void;
  onSubmit?: (fileData: any) => void;
}

/**
 * File upload page component for Bulk Upload functionality.
 * For asset_images: two-zone upload (ZIP + Excel mapping file).
 * For all other types: single-file upload (unchanged behaviour).
 */
const BulkUploadFilePage: React.FC<BulkUploadFilePageProps> = ({
  apiEndpoint,
  onCancel,
  onSubmit
}) => {
  const { type } = useParams<{ type: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const action: BulkAction = (location.state as { action?: BulkAction })?.action ?? 'add';

  const isAssetImages = type === 'asset_images';

  // Single-file state (non-asset_images)
  const [file, setFile] = useState<File | null>(null);

  // Two-file state (asset_images)
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [mappingFile, setMappingFile] = useState<File | null>(null);
  const [zipProgress, setZipProgress] = useState<number>(0);
  const [mappingProgress, setMappingProgress] = useState<number>(0);

  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // ── Progress simulation ──────────────────────────────────────────────────────

  const simulateProgress = (setProgress: React.Dispatch<React.SetStateAction<number>>) => {
    setProgress(0);
    const interval = setInterval(() => {
      setProgress((prev) => {
        const next = prev + 10;
        if (next >= 100) { clearInterval(interval); return 100; }
        return next;
      });
    }, 500);
  };

  const simulateUpload = () => simulateProgress(setUploadProgress);

  // ── Single-file handlers (non-asset_images) ──────────────────────────────────

  const handleFileSelected = (selectedFile: File) => {
    const validExtensions = ['.xlsx', '.xls', '.csv'];
    const ext = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
    if (!validExtensions.includes(ext)) {
      setError(`Invalid file type. Please upload ${validExtensions.join(', ')} files only.`);
      return;
    }
    setFile(selectedFile);
    setError(null);
    simulateUpload();
  };

  const handleDrop = useCallback((event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (event.dataTransfer.files?.length > 0) handleFileSelected(event.dataTransfer.files[0]);
  }, []);

  const handleDragOver = useCallback((event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
  }, []);

  const handleFileInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files?.length > 0) handleFileSelected(event.target.files[0]);
  };

  const handleRemoveFile = () => {
    setFile(null);
    setUploadProgress(0);
    setIsUploading(false);
  };

  // ── Two-file handlers (asset_images) ─────────────────────────────────────────

  const handleZipSelected = (selectedFile: File) => {
    const ext = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
    if (ext !== '.zip') {
      setError('Invalid file type for images. Please upload a .zip file.');
      return;
    }
    setZipFile(selectedFile);
    setError(null);
    simulateProgress(setZipProgress);
  };

  const handleMappingSelected = (selectedFile: File) => {
    const ext = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
    if (!['.xlsx', '.xls'].includes(ext)) {
      setError('Invalid file type for mapping. Please upload an .xlsx or .xls file.');
      return;
    }
    setMappingFile(selectedFile);
    setError(null);
    simulateProgress(setMappingProgress);
  };

  const makeDropHandler = (handler: (f: File) => void) =>
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      if (event.dataTransfer.files?.length > 0) handler(event.dataTransfer.files[0]);
    };

  const makeInputHandler = (handler: (f: File) => void) =>
    (event: React.ChangeEvent<HTMLInputElement>) => {
      if (event.target.files?.length > 0) handler(event.target.files[0]);
    };

  // ── Upload ────────────────────────────────────────────────────────────────────

  const handleUpload = async () => {
    if (!type) return;

    try {
      setIsUploading(true);
      const endpoint = `${apiEndpoint}/${type}`;

      let response: any;
      if (isAssetImages) {
        if (!zipFile || !mappingFile) return;
        response = await uploadBulkFile(endpoint, zipFile, action, mappingFile);
      } else {
        if (!file) return;
        response = await uploadBulkFile(endpoint, file, action);
      }

      if (onSubmit) {
        onSubmit(response);
      } else {
        navigate(`/bulk-upload/${type}`);
      }
    } catch (err) {
      console.error('Error uploading file:', err);
      setError(getErrorMessage(err, 'Failed to upload file. Please try again.'));
      setIsUploading(false);
    }
  };

  const handleCancel = () => {
    if (onCancel) {
      onCancel();
    } else {
      navigate(`/bulk-upload/${type}`);
    }
  };

  const handleBrowseClick = (inputId: string) => {
    document.getElementById(inputId)?.click();
  };

  // ── Reusable drop-zone ───────────────────────────────────────────────────────

  const renderDropZone = (
    inputId: string,
    accept: string,
    label: string,
    note: string,
    onDrop: (e: React.DragEvent<HTMLDivElement>) => void,
    onInput: (e: React.ChangeEvent<HTMLInputElement>) => void,
  ) => (
    <Paper
      className={styles.dropZone}
      onDrop={onDrop}
      onDragOver={handleDragOver}
      elevation={0}
    >
      <CloudUploadIcon className={styles.uploadIcon} />
      <Typography variant="h6">{label}</Typography>
      <Typography variant="body2" color="textSecondary" sx={{ mb: 0.5 }}>
        {note}
      </Typography>
      <Typography variant="body2" color="textSecondary">
        Supported formats: {accept}
      </Typography>
      <Button
        variant="contained"
        color="primary"
        onClick={() => handleBrowseClick(inputId)}
        sx={{ mt: 2 }}
      >
        Browse Files
      </Button>
      <input
        id={inputId}
        type="file"
        accept={accept}
        onChange={onInput}
        style={{ display: 'none' }}
      />
    </Paper>
  );

  // ── Reusable uploaded-file row ───────────────────────────────────────────────

  const renderUploadedFile = (
    f: File,
    progress: number,
    onRemove: () => void,
  ) => (
    <Paper className={styles.uploadedFile} elevation={0}>
      <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
        <Box sx={{ flex: 1 }}>
          <Typography variant="body1">{f.name}</Typography>
        </Box>
        {!isUploading && (
          <IconButton size="small" onClick={onRemove} sx={{ ml: 'auto' }}>
            <CloseIcon fontSize="small" />
          </IconButton>
        )}
      </Box>
      <Box sx={{ width: '100%', mt: 1 }}>
        <LinearProgress
          variant="determinate"
          value={progress}
          color="primary"
          sx={{
            height: 8,
            borderRadius: 4,
            backgroundColor: '#EFF3F6',
            '& .MuiLinearProgress-bar': { backgroundColor: 'primry.main' },
          }}
        />
        <Typography variant="body2" color="textSecondary" sx={{ mt: 0.5, textAlign: 'right' }}>
          {progress}%
        </Typography>
      </Box>
    </Paper>
  );

  // ── Render ────────────────────────────────────────────────────────────────────

  const isSubmitDisabled = isUploading || (isAssetImages ? !zipFile || !mappingFile : !file);

  return (
    <Box className={styles.uploadPageContainer}>
      <Box className={styles.uploadPageHeader}>
        <Typography variant="h4" component="h1">
          {action === 'multi_value' ? 'Bulk Multi-Value Update' : action === 'edit' ? 'Bulk Update' : 'Bulk Upload'}
          {type ? ` - ${type.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(' ')}` : ''}
        </Typography>
        {!isAssetImages && (
          <Chip
            label={
              action === 'multi_value'
                ? 'Multi-Value Update Mode'
                : action === 'edit'
                ? 'Update Mode'
                : 'Create Mode'
            }
            size="small"
            sx={{
              mt: 1,
              backgroundColor: action === 'multi_value' ? '#FFF3E0' : action === 'edit' ? '#E3F2FD' : '#E8F5E9',
              color: action === 'multi_value' ? '#E65100' : action === 'edit' ? '#1565C0' : '#2E7D32',
              fontWeight: 600,
            }}
          />
        )}
        {isAssetImages ? (
          <Alert severity="info" sx={{ mt: 1 }}>
            Upload a ZIP file containing images, then upload the filled mapping template
            (download it from the previous screen). Images are uploaded per row — the same
            image name on multiple rows creates separate copies.
          </Alert>
        ) : (
          <Typography variant="body2" color="textSecondary" sx={{ mt: 0.5 }}>
            {action === 'multi_value'
              ? 'Upload a file to add Multiple-Choice field values. Repeat the same id on multiple rows to select more than one value per column — new selections are merged with what’s already saved; existing selections are never removed.'
              : action === 'edit'
              ? 'Upload a file to update existing records. Only provided fields will be changed.'
              : 'Upload a file to add new records.'}
          </Typography>
        )}
      </Box>

      {error && (
        <Box sx={{ backgroundColor: '#FFECFC', color: '#9D0F41', p: 2, borderRadius: 1, mb: 2 }}>
          <Typography>{error}</Typography>
        </Box>
      )}

      {isAssetImages ? (
        /* ── Two-zone layout for asset_images ──────────────────────────────── */
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Zone 1: ZIP */}
          <Box>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
              Step 1 — Images ZIP
            </Typography>
            {!zipFile
              ? renderDropZone(
                  'zip-file-input',
                  '.zip',
                  'Drop ZIP file here or click to upload',
                  'Pack all images into a single ZIP. Files must be in the root (no sub-folders).',
                  makeDropHandler(handleZipSelected),
                  makeInputHandler(handleZipSelected),
                )
              : (
                <Box className={styles.uploadedFileSection}>
                  {renderUploadedFile(zipFile, zipProgress, () => { setZipFile(null); setZipProgress(0); })}
                </Box>
              )
            }
          </Box>

          {/* Zone 2: Mapping file */}
          <Box>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
              Step 2 — Image Mapping File (Excel)
            </Typography>
            {!mappingFile
              ? renderDropZone(
                  'mapping-file-input',
                  '.xlsx,.xls',
                  'Drop mapping file here or click to upload',
                  'Download the mapping template, fill in Asset ID and Image Name columns, then upload here.',
                  makeDropHandler(handleMappingSelected),
                  makeInputHandler(handleMappingSelected),
                )
              : (
                <Box className={styles.uploadedFileSection}>
                  {renderUploadedFile(mappingFile, mappingProgress, () => { setMappingFile(null); setMappingProgress(0); })}
                </Box>
              )
            }
          </Box>
        </Box>
      ) : (
        /* ── Single-zone layout for all other types ─────────────────────────── */
        <>
          {!file && (
            <Paper
              className={styles.dropZone}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              elevation={0}
            >
              <CloudUploadIcon className={styles.uploadIcon} />
              <Typography variant="h6">Drop file here or click to upload</Typography>
              <Typography variant="body2" color="textSecondary">
                Supported formats: .xlsx, .xls, .csv
              </Typography>
              <Button
                variant="contained"
                color="primary"
                onClick={() => handleBrowseClick('file-input')}
                sx={{ mt: 2 }}
              >
                Browse Files
              </Button>
              <input
                id="file-input"
                type="file"
                accept=".xlsx,.xls,.csv"
                onChange={handleFileInputChange}
                style={{ display: 'none' }}
              />
            </Paper>
          )}

          {file && (
            <Box className={styles.uploadedFileSection}>
              <Typography variant="h6" sx={{ mb: 2 }}>Uploaded File</Typography>
              {renderUploadedFile(file, uploadProgress, handleRemoveFile)}
            </Box>
          )}
        </>
      )}

      {/* Action buttons */}
      <Box className={styles.actionButtons}>
        <Button
          variant="outlined"
          color="primary"
          onClick={handleCancel}
          disabled={isUploading}
        >
          Cancel
        </Button>
        <Button
          variant="contained"
          color="primary"
          onClick={handleUpload}
          disabled={isSubmitDisabled}
        >
          {isAssetImages
            ? 'Upload Images'
            : action === 'multi_value'
            ? 'Apply'
            : action === 'edit'
            ? 'Update'
            : 'Submit'}
        </Button>
      </Box>
    </Box>
  );
};

export default BulkUploadFilePage;
