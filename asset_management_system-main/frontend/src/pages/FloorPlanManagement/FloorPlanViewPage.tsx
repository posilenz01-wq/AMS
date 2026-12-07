import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';
import {
  Box,
  Button,
  Card,
  CardContent,
  CardHeader,
  Link,
  Alert,
  CircularProgress,
  Divider,
  Typography,
} from '@mui/material';
import {
  Download as DownloadIcon,
} from '@mui/icons-material';
import { formatDate as formatDateUtil } from '../../utils/formatters';
import { FloorPlan } from '../../types/floorPlan.types';
import toast from '../../utils/toast';
import Images from '../../assets/Images';
import { downloadDocument, getDocumentUrl } from '../../services/documentService';
import { useGetFloorPlanByIdQuery } from '../../store/api/floorPlanApi';
import FloorPlanControls from '../../components/floorPlans/FloorPlanControls/FloorPlanControls';
import styles from '../AssetManagement/AssetDetails/AssetDetails.module.scss';

const FloorPlanViewPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  // Auto pagination navigation for back functionality
  const { backToListing } = useCompletePaginationNavigation(navigate, '/floor-plans');

  // Use RTK Query hook instead of service call
  const {
    data: floorPlan,
    isLoading: loading,
    isError,
    error: floorPlanError,
  } = useGetFloorPlanByIdQuery(id!, {
    skip: !id, // Skip query if no id
  });

  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  // Zoom / pan state for the preview
  const [zoom, setZoom] = useState(1);
  const [panX, setPanX] = useState(0);
  const [panY, setPanY] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const dragStart = useRef({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);

  const handleZoomIn = useCallback(() => setZoom((z: number) => Math.min(z * 1.2, 5)), []);
  const handleZoomOut = useCallback(() => setZoom((z: number) => Math.max(z / 1.2, 0.1)), []);
  const handleZoomChange = useCallback((_: Event, value: number | number[]) => setZoom(value as number), []);

  const handleResetView = useCallback(() => {
    setZoom(1);
    setPanX(0);
    setPanY(0);
  }, []);

  const handleFitToScreen = useCallback(() => {
    const container = containerRef.current;
    const img = imageRef.current;
    if (!container || !img) return;
    const w = img.naturalWidth || img.width || 1;
    const h = img.naturalHeight || img.height || 1;
    const scale = Math.min(container.clientWidth / w, (container.clientHeight) / h, 1);
    setZoom(scale);
    setPanX((container.clientWidth - w * scale) / 2);
    setPanY((container.clientHeight - h * scale) / 2);
  }, []);

  const handleFullscreen = useCallback(() => {
    if (!isFullscreen) {
      containerRef.current?.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  }, [isFullscreen]);

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.button !== 0) return;
    e.preventDefault();
    dragStart.current = { x: e.clientX - panX, y: e.clientY - panY };
    setIsDragging(true);
  }, [panX, panY]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDragging) return;
    setPanX(e.clientX - dragStart.current.x);
    setPanY(e.clientY - dragStart.current.y);
  }, [isDragging]);

  const handleMouseUp = useCallback(() => setIsDragging(false), []);

  const handleWheel = useCallback((e: React.WheelEvent) => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    setZoom((z: number) => Math.max(0.1, Math.min(5, z * delta)));
  }, []);

  // Load the floor plan preview image via document inline API
  useEffect(() => {
    if (!floorPlan) return;
    const documentId = floorPlan.preview_document || floorPlan.original_document;
    if (!documentId) return;

    let cancelled = false;
    let blobUrl: string | null = null;

    const loadPreview = async () => {
      setPreviewLoading(true);
      setPreviewError(null);
      try {
        blobUrl = await getDocumentUrl(documentId);
        if (!cancelled) {
          setPreviewUrl(blobUrl);
        } else {
          URL.revokeObjectURL(blobUrl);
        }
      } catch {
        if (!cancelled) {
          setPreviewError('Failed to load floor plan preview.');
        }
      } finally {
        if (!cancelled) setPreviewLoading(false);
      }
    };

    loadPreview();

    return () => {
      cancelled = true;
    };
  }, [floorPlan?.preview_document, floorPlan?.original_document]);

  // Revoke previous blob URL to avoid memory leaks
  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleDownload = async () => {
    if (!floorPlan?.original_document) return;
    
    try {
      await downloadDocument(floorPlan.original_document);
      toast.success('Floor plan downloaded successfully');
    } catch (error) {
      console.error('Download failed:', error);
      toast.error('Failed to download floor plan');
    }
  };

  // Format date function
  const formatDate = (dateString?: string) => {
    if (!dateString) return '--';
    return formatDateUtil(dateString, 'MM-dd-yyyy', dateString);
  };

  // Loading state
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Floor Plan View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (isError || !floorPlan) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Floor Plan View
        </h3>
        <Alert severity="error">
          {floorPlanError ? 'Failed to load floor plan details' : 'Floor plan not found'}
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={() => backToListing()} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Floor Plan View
      </h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.assetDetWrapper}`}>
            {/* Basic Details Card */}
            <div className={`${styles.assetDetContainer} bordered r10`}>
              <h4>{floorPlan.name}</h4>
              
              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Name</label>
                    <h5 className="body1">{floorPlan.name || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">{floorPlan.description || '--'}</h5>
                  </div>
                  <div className="col">
                    <label className="label">File Name</label>
                    <h5 className="body1">
                      {floorPlan.original_document_detail?.filename || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Location</label>
                    <h5 className="body1">
                      {floorPlan.location_detail?.name || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col mt_10">
                    <label className="label">Created Date</label>
                    <h5 className="body1">{formatDate(floorPlan.created_at)}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Updated Date</label>
                    <h5 className="body1">{formatDate(floorPlan.updated_at)}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {floorPlan.created_by_detail?.name || floorPlan.created_by_name || '--'}
                    </h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {floorPlan.updated_by_detail?.name || floorPlan.updated_by_name || '--'}
                    </h5>
                  </div>
                </div>
              </section>
            </div>

            {/* Floor Plan Preview Card */}
            <Card sx={{ mt: 4, borderRadius: 3, boxShadow: 3 }}>
              <CardHeader
                title={
                  <h5 style={{ margin: 0, fontWeight: 600 }}>
                    {floorPlan.original_document_detail?.filename || 'Floor Plan'}
                  </h5>
                }
                action={
                  <Button
                    variant="outlined"
                    startIcon={<DownloadIcon />}
                    onClick={handleDownload}
                    sx={{
                      borderRadius: 2,
                      textTransform: 'none',
                      fontWeight: 500
                    }}
                  >
                    Download
                  </Button>
                }
                sx={{ pb: 1 }}
              />
              <Divider />
              <CardContent sx={{ p: 0 }}>
                {/* Zoom / pan controls toolbar */}
                <FloorPlanControls
                  zoom={zoom}
                  onZoomIn={handleZoomIn}
                  onZoomOut={handleZoomOut}
                  onZoomChange={handleZoomChange}
                  onFitToScreen={handleFitToScreen}
                  onResetView={handleResetView}
                  onFullscreen={handleFullscreen}
                  isFullscreen={isFullscreen}
                  floorPlanName={floorPlan.original_document_detail?.filename || floorPlan.name}
                  isLoading={previewLoading}
                />
                <Box
                  ref={containerRef}
                  sx={{
                    position: 'relative',
                    bgcolor: 'grey.50',
                    borderRadius: '0 0 12px 12px',
                    overflow: 'hidden',
                    height: 560,
                    cursor: isDragging ? 'grabbing' : 'grab',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    userSelect: 'none',
                  }}
                  onMouseDown={handleMouseDown}
                  onMouseMove={handleMouseMove}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseUp}
                  onWheel={handleWheel}
                >
                  {previewLoading && (
                    <Box display="flex" flexDirection="column" alignItems="center" gap={2} py={4}>
                      <CircularProgress />
                      <Typography variant="body2" color="text.secondary">
                        Loading preview...
                      </Typography>
                    </Box>
                  )}
                  {!previewLoading && previewError && (
                    <Alert severity="error" sx={{ m: 2 }}>
                      {previewError}
                    </Alert>
                  )}
                  {!previewLoading && !previewError && previewUrl && (
                    <Box
                      sx={{
                        transform: `translate(${panX}px, ${panY}px) scale(${zoom})`,
                        transformOrigin: 'top left',
                        transition: isDragging ? 'none' : 'transform 0.1s ease-out',
                        display: 'inline-block',
                        position: 'absolute',
                        top: 0,
                        left: 0,
                      }}
                    >
                      <img
                        ref={imageRef}
                        src={previewUrl}
                        alt={floorPlan.name}
                        onLoad={handleFitToScreen}
                        draggable={false}
                        style={{
                          display: 'block',
                          maxWidth: 'none',
                          pointerEvents: 'none',
                          userSelect: 'none',
                        }}
                      />
                    </Box>
                  )}
                  {!previewLoading && !previewError && !previewUrl && (
                    <Typography variant="body2" color="text.secondary" py={4}>
                      No preview available.
                    </Typography>
                  )}
                  {/* Status bar */}
                  {previewUrl && (
                    <Box
                      sx={{
                        position: 'absolute',
                        bottom: 0,
                        left: 0,
                        right: 0,
                        px: 2,
                        py: 0.5,
                        display: 'flex',
                        justifyContent: 'space-between',
                        bgcolor: 'rgba(255,255,255,0.85)',
                        borderTop: 1,
                        borderColor: 'divider',
                        fontSize: '0.75rem',
                        color: 'text.secondary',
                      }}
                    >
                      <Typography variant="caption">
                        {floorPlan.location_detail?.name || '--'}
                      </Typography>
                      <Typography variant="caption">
                        Zoom: {Math.round(zoom * 100)}%
                        {floorPlan.width && floorPlan.height
                          ? ` | ${floorPlan.width}×${floorPlan.height}px`
                          : ''}
                      </Typography>
                    </Box>
                  )}
                </Box>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FloorPlanViewPage;