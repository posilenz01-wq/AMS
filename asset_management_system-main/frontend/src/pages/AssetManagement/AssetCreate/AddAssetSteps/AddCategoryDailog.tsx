import React from 'react';
import {
  Dialog,
  DialogContent,
} from '@mui/material';
import AssetCategoryForm from '@/components/assetCategories/AssetCategoryForm/AssetCategoryForm';

interface AddCategoryDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (categoryId: string, categoryName: string) => void;
}

const AddCategoryDialog: React.FC<AddCategoryDialogProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const handleSuccess = (categoryId: string, categoryName: string) => {
    // Call the parent's onSuccess callback
    onSuccess(categoryId, categoryName);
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
        <AssetCategoryForm
          isEdit={false}
          isDialog={true}
          onSuccess={handleSuccess}
          onClose={onClose}
        />
      </DialogContent>
    </Dialog>
  );
};

export default AddCategoryDialog;
