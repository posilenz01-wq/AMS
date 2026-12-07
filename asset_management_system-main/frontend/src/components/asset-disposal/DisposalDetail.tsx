import React from 'react';

import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';

import { Download as DownloadIcon } from '@mui/icons-material';
import {
  fetchDisposalRequestById,
  uploadDisposalDocument,
  updateDisposalRequest,
  WorkflowInstanceDetail,
  DisposalRequestDetail,
  DisposalItemDetail,
  DocumentItem,
} from '../../store/slices/assetDisposalSlice';
import { RootState, AppDispatch } from '../../store/store';
import { ErrorResponse } from '../../store/slices/assetDisposalSlice';
import FileUploader from '../common/FileUploader';
import { downloadDocument } from '@/services/documentService';
import { useCurrency } from '@/components/common/CurrencyFormat';
import CustomFieldsDisplay from '@/components/common/CustomFieldsDisplay';
import { useToast } from '../../components/common/Toast/ToastProvider';
import { PermissionButton } from '../common/PermissionButton';

interface DisposalDetailProps {
  id: string;
  onUploadSuccess?: () => void;
}

// A document plus the asset (disposal detail) it was uploaded against
type DisposalDocumentItem = DocumentItem & { asset_label?: string };

const DisposalDetail: React.FC<DisposalDetailProps> = ({
  id,
  onUploadSuccess,
}) => {
  const dispatch = useDispatch<AppDispatch>();
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [submitting, setSubmitting] = React.useState(false);
  const { showToast } = useToast();

  // Get the asset disposal state with null checks
  const assetDisposalState = useSelector((state: RootState) => {
    return state.assetDisposal;
  });

  // Add null checks to prevent errors if the state is not properly initialized
  const requestLoading = assetDisposalState?.disposalRequest?.loading || false;
  const currencySymbol = useCurrency().currencySymbol;
  // Force a re-render when the disposal request data changes
  const disposalRequest = useSelector((state: RootState) => {
    const data = state.assetDisposal?.disposalRequest?.data;
    return data || null;
  });

  const documentsLoading =
    assetDisposalState?.disposalDocuments?.loading || false;
  // const documents = assetDisposalState?.disposalDocuments?.data || [];

  const handleSubmitForApproval = () => {
    if (!id) return;

    setSubmitting(true);
    dispatch(updateDisposalRequest({ id, data: {} }))
      .unwrap()
      .then(() => {
        // Refresh the request data to get updated status
        dispatch(fetchDisposalRequestById(String(id)));
        setSubmitting(false);
      })
      .catch((error: ErrorResponse) => {
        setSubmitting(false);
      });
  };

  const handleDocumentUpload = () => {
    if (!selectedFile || !id) return;

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);

      dispatch(uploadDisposalDocument({ id, formData }))
        .unwrap()
        .then(() => {
          setSelectedFile(null); // Clear after upload
          if (onUploadSuccess) onUploadSuccess();
        })
        .catch((error: ErrorResponse) => {
          console.error('Error uploading document:', error);
        });
    } catch (error: unknown) {
      console.error('Error dispatching upload action:', error);
    }
  };

  const handleDownload = async () => {
    const documentId = disposalRequest?.permit_detail?.document;
    if (!documentId) {
      showToast('Permit is not available yet. It is generated once the request is approved.', 'warning');
      return;
    }

    try {
      await downloadDocument(documentId);
      showToast('Asset Disposal Permit downloaded successfully!', 'success');
    } catch {
      showToast('Failed to download permit', 'error');
    }
  };


  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'pending':
        return '#FFA500'; // Orange
      case 'approved':
        return '#4CAF50'; // Green
      case 'rejected':
        return '#F44336'; // Red
      case 'completed':
        return '#2196F3'; // Blue
      default:
        return '#757575'; // Grey
    }
  };

  if (requestLoading) {
    return (
      <Box display="flex" justifyContent="center" my={4}>
        <CircularProgress />
      </Box>
    );
  }

  // Use either Redux data or direct API data
  const finalDisposalRequest = disposalRequest;

  // Add more detailed debugging for the not found case
  if (!finalDisposalRequest) {
    // If we're still loading, show a loading indicator instead of "not found"
    if (requestLoading) {
      return (
        <Box display="flex" justifyContent="center" my={4}>
          <CircularProgress />
        </Box>
      );
    }

    return (
      <Box my={4}>
        <Typography variant="h6" color="error">
          Disposal request not found
        </Typography>
        <Button
          variant="contained"
          color="primary"
          onClick={() => {
            if (id) {
              dispatch(fetchDisposalRequestById(String(id)));
            }
          }}
          sx={{ mt: 2 }}
        >
          Retry
        </Button>
      </Box>
    );
  }

  // Type assertion for workflow steps
  const workflowInformation: WorkflowInstanceDetail | null =
    finalDisposalRequest.workflow_instance_detail ?? null;

  // Get assets detail from the details array
  const assetsDetail: DisposalItemDetail[] =
    finalDisposalRequest.details ?? [];

  // Extract documents from the request.
  // Supporting documents are attached to each disposal detail (one row per asset),
  // so the API returns them as details[].documents_detail - never on the request itself.
  const extractDocumentDetails = (disposalRequest: DisposalRequestDetail) => {
    const seen = new Set<string>();
    const documents: DisposalDocumentItem[] = [];

    const addDocument = (doc?: DocumentItem, assetLabel?: string) => {
      if (!doc?.id || seen.has(doc.id)) return;
      seen.add(doc.id);
      documents.push({ ...doc, asset_label: assetLabel });
    };

    (disposalRequest.details ?? []).forEach((detail) => {
      const assetLabel =
        detail.asset_detail?.asset_tag || detail.asset_detail?.asset_name;
      (detail.documents_detail ?? []).forEach((doc) =>
        addDocument(doc, assetLabel)
      );
    });

    // Fallback for responses that carry the documents on the request itself
    (disposalRequest.documents ?? []).forEach((doc) => addDocument(doc));

    return documents;
  };

  const documentDetail = extractDocumentDetails(finalDisposalRequest);

  // Check if request is in draft status
  const isDraft = finalDisposalRequest.status?.toLowerCase() === 'draft';

  return (
    <Card>
      <CardContent>
        <Box
          display="flex"
          justifyContent="flex-start"
          alignItems="center"
          mb={2}
          gap={2}
        >
          <Typography variant="h5">Disposal Request Details</Typography>
          <Box display="flex" alignItems="center" gap={1}>
            {isDraft && (
              <Button
                variant="contained"
                color="primary"
                onClick={handleSubmitForApproval}
                disabled={submitting}
              >
                {submitting ? (
                  <CircularProgress size={20} />
                ) : (
                  'Submit for Approval'
                )}
              </Button>
            )}
            <Chip
              label={finalDisposalRequest.status_display || 'Pending'}
              sx={{
                backgroundColor: getStatusColor(
                  finalDisposalRequest.status || 'Pending'
                ),
                color: 'white',
              }}
            />
            <PermissionButton 
              module="permit"
              permissionAction="view"
              fallbackPermission="download_at_permit"
              variant="contained" 
              color="primary" 
              onClick={handleDownload}
              className="button button__solid--primary"
              sx={{ ml: 'auto' }}
            >
              Download Permit
            </PermissionButton>
          </Box>
        </Box>
        <Divider sx={{ mb: 3 }} />

        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: { xs: 2, md: 3 } }}>
          <Box sx={{ width: { xs: '100%', md: '48%' } }}>
            <Typography variant="subtitle1" gutterBottom>
              Request Information
            </Typography>
            <Paper variant="outlined" sx={{ p: { xs: 1.5, sm: 2 }, mb: 3 }}>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Request ID
                  </Typography>
                  <Typography variant="body1">
                    {finalDisposalRequest.id}
                  </Typography>
                </Box>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Created At
                  </Typography>
                  <Typography variant="body1">
                    {finalDisposalRequest.created_at
                      ? new Date(finalDisposalRequest.created_at).toLocaleString('en-US')
                      : 'N/A'}
                  </Typography>
                </Box>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Created By
                  </Typography>
                  <Typography variant="body1">
                    {finalDisposalRequest.created_by_detail
                      ? `${finalDisposalRequest.created_by_detail.name}`.trim() ||
                        finalDisposalRequest.created_by_detail.email
                      : 'N/A'}
                  </Typography>
                </Box>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Updated At
                  </Typography>
                  <Typography variant="body1">
                    {finalDisposalRequest.updated_at
                      ? new Date(finalDisposalRequest.updated_at).toLocaleString('en-US')
                      : 'N/A'}
                  </Typography>
                </Box>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Updated By
                  </Typography>
                  <Typography variant="body1">
                    {finalDisposalRequest.updated_by_detail
                      ? `${finalDisposalRequest.updated_by_detail.name}`.trim() ||
                        finalDisposalRequest.updated_by_detail.email
                      : 'N/A'}
                  </Typography>
                </Box>
                <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                  <Typography variant="body2" color="textSecondary">
                    Disposal Date
                  </Typography>
                  <Typography variant="body1">
                    {Array.isArray(finalDisposalRequest?.details) &&
                    finalDisposalRequest.details.length > 0
                      ? new Date(
                          finalDisposalRequest.details[0].disposal_date
                        ).toLocaleDateString('en-US')
                      : 'N/A'}
                  </Typography>
                </Box>
                <Box sx={{ width: '100%' }}>
                  <Typography variant="body2" color="textSecondary">
                    Reason for Disposal
                  </Typography>
                  <Typography variant="body1">
                    {Array.isArray(finalDisposalRequest?.details) &&
                    finalDisposalRequest.details.length > 0
                      ? finalDisposalRequest.details[0].reason
                      : 'N/A'}
                  </Typography>
                </Box>
                {Array.isArray(finalDisposalRequest?.details) &&
                  finalDisposalRequest.details.length > 0 &&
                  finalDisposalRequest.details[0].sold_value !== undefined &&
                  finalDisposalRequest.details[0].sold_value !== null && (
                    <Box sx={{ width: { xs: '100%', sm: '45%' } }}>
                      <Typography variant="body2" color="textSecondary">
                        Sold Value
                      </Typography>
                      <Typography variant="body1">
                        {currencySymbol}
                        {typeof finalDisposalRequest.details[0].sold_value ===
                        'number'
                          ? finalDisposalRequest.details[0].sold_value.toFixed(
                              2
                            )
                          : finalDisposalRequest.details[0].sold_value}
                      </Typography>
                    </Box>
                  )}
                {Array.isArray(finalDisposalRequest?.details) &&
                  finalDisposalRequest.details.length > 0 &&
                  finalDisposalRequest.details[0].comments && (
                    <Box sx={{ width: '100%' }}>
                      <Typography variant="body2" color="textSecondary">
                        Comments
                      </Typography>
                      <Typography variant="body1">
                        {finalDisposalRequest.details[0].comments}
                      </Typography>
                    </Box>
                  )}
               </Box>
             </Paper>
           </Box>

          <Box sx={{ width: { xs: '100%', md: '48%' } }}>
            <Typography variant="subtitle1" gutterBottom>
              Workflow Status
            </Typography>
            <Paper variant="outlined" sx={{ p: { xs: 1.5, sm: 2 }, mb: 3 }}>
              {workflowInformation ? (
                <Box>
                  <Box sx={{ mb: 1, display: 'flex', alignItems: 'center' }}>
                    <Chip
                      size="small"
                      label={workflowInformation.status_display || 'Unknown'}
                      sx={{
                        backgroundColor: getStatusColor(
                          workflowInformation.status || 'Unknown'
                        ),
                        color: 'white',
                        mr: 1,
                      }}
                    />
                    <Typography variant="body2">
                      {workflowInformation.current_approval_level ||
                        'Unknown Step'}
                    </Typography>
                  </Box>
                </Box>
              ) : (
                <Typography variant="body2">
                  No workflow information available
                </Typography>
              )}
            </Paper>
          </Box>

          <Box sx={{ width: '100%', mt: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Assets to be Disposed
            </Typography>
            <TableContainer
              component={Paper}
              variant="outlined"
              sx={{ overflowX: 'auto' }}
            >
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Asset Tag</TableCell>
                    <TableCell>Asset Name</TableCell>
                    <TableCell>Category</TableCell>
                    <TableCell
                      sx={{ display: { xs: 'none', md: 'table-cell' } }}
                    >
                      Location
                    </TableCell>
                    <TableCell
                      sx={{ display: { xs: 'none', sm: 'table-cell' } }}
                    >
                      Department
                    </TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {assetsDetail.length > 0 ? (
                    assetsDetail.map((asset, index) => (
                      <TableRow key={asset.id || `asset-${index}`}>
                        <TableCell>{asset?.asset_detail?.asset_tag}</TableCell>
                        <TableCell>{asset?.asset_detail?.asset_name}</TableCell>
                        <TableCell>
                          {asset?.asset_detail?.asset_category_detail?.name ||
                            'N/A'}
                        </TableCell>
                        <TableCell
                          sx={{ display: { xs: 'none', md: 'table-cell' } }}
                        >
                          {asset?.asset_detail?.location_detail?.location_hierarchy ??
                            asset?.asset_detail?.location_detail?.name ??
                            'N/A'
                          }
                        </TableCell>
                        <TableCell
                          sx={{ display: { xs: 'none', sm: 'table-cell' } }}
                        >
                          {asset?.asset_detail?.department_detail?.name || 'N/A'}
                        </TableCell>
                      </TableRow>
                    ))
                  ) : (
                    <TableRow>
                      <TableCell colSpan={5} align="center">
                        No assets found
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </Box>

          {/* Custom Form Details Section */}
          {finalDisposalRequest.custom_fields_detail && Object.keys(finalDisposalRequest.custom_fields_detail).length > 0 && (
            <Box sx={{ width: '100%', mt: 2 }}>
              <Paper variant="outlined" sx={{ p: { xs: 1.5, sm: 2 }, mb: 3 }}>
                <CustomFieldsDisplay
                  customFields={finalDisposalRequest.custom_fields_detail}
                  title="Custom Form Details"
                  sectionClassName=""
                  columnClassName="col_50 mt_10 mb_10"
                  entityType="asset_disposal"
                />
              </Paper>
            </Box>
          )}

          <Box sx={{ width: '100%', mt: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Documents
            </Typography>
            <Paper variant="outlined" sx={{ p: { xs: 1.5, sm: 2 } }}>
              {documentsLoading ? (
                <CircularProgress size={24} />
              ) : (
                <>
                  {Array.isArray(documentDetail) &&
                  documentDetail.length > 0 ? (
                    <Box>
                      {documentDetail.map((doc) => (
                        <Box
                          key={doc?.id || `doc-${Math.random()}`}
                          sx={{
                            display: 'flex',
                            alignItems: 'center',
                            mb: 1,
                            p: 1,
                            borderRadius: 1,
                            bgcolor: 'background.default',
                          }}
                        >
                          <Box sx={{ flexGrow: 1 }}>
                            <Typography variant="body2">
                              {doc?.filename}
                              {doc?.file_type && ` (${doc?.file_type})`}
                            </Typography>
                            {doc?.asset_label && assetsDetail.length > 1 && (
                              <Typography
                                variant="caption"
                                color="textSecondary"
                              >
                                {doc.asset_label}
                              </Typography>
                            )}
                          </Box>
                          {doc?.id && (
                            <Button
                              startIcon={<DownloadIcon />}
                              onClick={() => downloadDocument(doc.id!)}
                            >
                              Download
                            </Button>
                          )}
                        </Box>
                      ))}
                    </Box>
                  ) : (
                    <Typography variant="body2">
                      No documents uploaded
                    </Typography>
                  )}

                  {finalDisposalRequest.status === 'draft' && (
                    <>
                      <Box sx={{ mt: 2 }}>
                        <Typography variant="subtitle2" gutterBottom>
                          Upload New Document
                        </Typography>
                        <FileUploader
                          files={[]}
                          onChange={(files) => {
                            if (files.length > 0) {
                              setSelectedFile(files[0]);
                            } else {
                              setSelectedFile(null);
                            }
                          }}
                        />
                        {selectedFile && (
                          <Button
                            variant="contained"
                            color="primary"
                            sx={{ mt: 2 }}
                            onClick={handleDocumentUpload}
                          >
                            Submit
                          </Button>
                        )}
                      </Box>
                    </>
                  )}
                </>
              )}
            </Paper>
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
};

export default DisposalDetail;
