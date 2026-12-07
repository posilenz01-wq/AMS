import React, { useState, useEffect } from 'react';
import {
  Box,
  IconButton,
  CircularProgress,
  Modal,
  Fade,
  Backdrop,
} from '@mui/material';
import {
  NavigateBefore as PreviousIcon,
  NavigateNext as NextIcon,
  Close as CloseIcon,
} from '@mui/icons-material';
import { getDocumentUrl } from '@/services/documentService';
import styles from './ImageGallery.module.scss';

interface ImageGalleryProps {
  images: { id: string }[];
  width?: string;
  height?: string;
  className?: string;
}

const ImageGallery: React.FC<ImageGalleryProps> = ({
  images,
  width = '120px',
  height = '80px',
  className = '',
}) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [imageUrls, setImageUrls] = useState<(string | null)[]>([]);
  const [loadingStates, setLoadingStates] = useState<boolean[]>([]);
  const [modalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    if (!images || images.length === 0) return;

    // Initialize loading states
    setLoadingStates(new Array(images.length).fill(true));

    let active = true;
    const urls: (string | null)[] = new Array(images.length).fill(null);

    const fetchImages = async () => {
      const fetchPromises = images.map(async (image, index) => {
        try {
          const url = await getDocumentUrl(image.id);
          if (active) {
            urls[index] = url;
            setImageUrls([...urls]);
            setLoadingStates(prev => {
              const newStates = [...prev];
              newStates[index] = false;
              return newStates;
            });
          } else {
            if (url) window.URL.revokeObjectURL(url);
          }
        } catch (err) {
          console.error(`Failed to load image ${image.id}:`, err);
          if (active) {
            setLoadingStates(prev => {
              const newStates = [...prev];
              newStates[index] = false;
              return newStates;
            });
          }
        }
      });

      await Promise.all(fetchPromises);
    };

    fetchImages();

    return () => {
      active = false;
      urls.forEach(url => {
        if (url) window.URL.revokeObjectURL(url);
      });
    };
  }, [images]);

  const handlePrevious = () => {
    setCurrentIndex(prev => (prev > 0 ? prev - 1 : prev));
  };

  const handleNext = () => {
    setCurrentIndex(prev => (prev < images.length - 1 ? prev + 1 : prev));
  };

  const handleImageClick = () => {
    setModalOpen(true);
  };

  const handleModalClose = () => {
    setModalOpen(false);
  };

  if (!images || images.length === 0) {
    return <span>--</span>;
  }

  const currentImageUrl = imageUrls[currentIndex];
  const isLoading = loadingStates[currentIndex];

  return (
    <>
      <Box className={`${styles.imageGalleryContainer} ${className}`}>
        <Box className={styles.imageWrapper}>
          {isLoading ? (
            <Box
              sx={{
                width,
                height,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                border: '1px solid #e0e0e0',
                borderRadius: '4px',
              }}
            >
              <CircularProgress size={20} />
            </Box>
          ) : currentImageUrl ? (
            <img
              src={currentImageUrl}
              alt={`Asset Image ${currentIndex + 1}`}
              width={width}
              height={height}
              style={{
                objectFit: 'cover',
                borderRadius: '4px',
                cursor: 'pointer',
                border: '1px solid #e0e0e0',
              }}
              onClick={handleImageClick}
            />
          ) : (
            <Box
              sx={{
                width,
                height,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                border: '1px solid #e0e0e0',
                borderRadius: '4px',
                color: '#666',
              }}
            >
              Image not available
            </Box>
          )}
        </Box>

        {images.length > 1 && (
          <Box className={styles.navigationContainer}>
            <IconButton
              onClick={handlePrevious}
              disabled={currentIndex === 0}
              size="small"
              className={styles.navButton}
              sx={{
                backgroundColor: currentIndex === 0 ? 'rgba(0, 0, 0, 0.12)' : 'primary.main',
                color: currentIndex === 0 ? 'rgba(0, 0, 0, 0.26)' : 'white',
                '&:hover': {
                  backgroundColor: currentIndex === 0 ? 'rgba(0, 0, 0, 0.12)' : 'primary.dark',
                },
                '&.Mui-disabled': {
                  backgroundColor: 'rgba(0, 0, 0, 0.12)',
                  color: 'rgba(0, 0, 0, 0.26)',
                },
                cursor: currentIndex === 0 ? 'not-allowed' : 'pointer',
              }}
            >
              <PreviousIcon fontSize="small" />
            </IconButton>
            
            <Box className={styles.imageCounter}>
              {currentIndex + 1}/{images.length}
            </Box>
            
            <IconButton
              onClick={handleNext}
              disabled={currentIndex === images.length - 1}
              size="small"
              className={styles.navButton}
              sx={{
                backgroundColor: currentIndex === images.length - 1 ? 'rgba(0, 0, 0, 0.12)' : 'primary.main',
                color: currentIndex === images.length - 1 ? 'rgba(0, 0, 0, 0.26)' : 'white',
                '&:hover': {
                  backgroundColor: currentIndex === images.length - 1 ? 'rgba(0, 0, 0, 0.12)' : 'primary.dark',
                },
                '&.Mui-disabled': {
                  backgroundColor: 'rgba(0, 0, 0, 0.12)',
                  color: 'rgba(0, 0, 0, 0.26)',
                },
                cursor: currentIndex === images.length - 1 ? 'not-allowed' : 'pointer',
              }}
            >
              <NextIcon fontSize="small" />
            </IconButton>
          </Box>
        )}
      </Box>

      {/* Image Modal */}
      <Modal
        open={modalOpen}
        onClose={handleModalClose}
        closeAfterTransition
        BackdropComponent={Backdrop}
        BackdropProps={{
          timeout: 500,
          sx: { backgroundColor: 'rgba(0, 0, 0, 0.8)' },
        }}
      >
        <Fade in={modalOpen}>
          <Box className={styles.modalContent}>
            <IconButton
              onClick={handleModalClose}
              className={styles.closeButton}
              size="small"
              sx={{
                position: 'absolute',
                top: 12,
                right: 12,
                color: 'white',
                backgroundColor: 'rgba(0, 0, 0, 0.5)',
                '&:hover': {
                  backgroundColor: 'rgba(0, 0, 0, 0.7)',
                },
                zIndex: 1,
                padding: '6px',
              }}
            >
              <CloseIcon sx={{ fontSize: '18px' }} />
            </IconButton>
            {currentImageUrl && !isLoading ? (
              <img
                src={currentImageUrl}
                alt={`Asset Image ${currentIndex + 1}`}
                className={styles.modalImage}
              />
            ) : (
              <CircularProgress sx={{ color: 'white' }} />
            )}
          </Box>
        </Fade>
      </Modal>
    </>
  );
};

export default ImageGallery;
