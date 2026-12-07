import React from 'react';
import {
  Dialog,
  DialogContent,
} from '@mui/material';
import LocationForm from '@/components/locations/LocationForm/LocationForm';

interface AddLocationDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (locationId: string, locationName: string) => void;
}

const AddLocationDialog: React.FC<AddLocationDialogProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const handleSuccess = (locationId: string, locationName: string) => {
    // Call the parent's onSuccess callback
    onSuccess(locationId, locationName);
    // Close the dialog
    onClose();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="md"
      scroll="body"
    >
      <DialogContent
        sx={{
          padding: 0,
          overflow: 'visible',
        }}
      >
        <LocationForm
          isEdit={false}
          isDialog={true}
          onSuccess={handleSuccess}
          onClose={onClose}
        />
      </DialogContent>
    </Dialog>
  );
};

export default AddLocationDialog;
