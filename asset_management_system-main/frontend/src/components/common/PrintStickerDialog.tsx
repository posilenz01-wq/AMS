import React, { useMemo, useState } from 'react';
import {
  Autocomplete,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  TextField,
} from '@mui/material';
import { useGetAssetTagTemplatesQuery, type AssetTagTemplate } from '@/store/api/assetApi';
import api from '@/services/api';
import { useToast } from '@/components/common/Toast/ToastProvider';

interface TemplateOption {
  id: string;
  label: string;
}

interface PrintStickerDialogProps {
  open: boolean;
  assetIds: string[];
  onClose: () => void;
}

const PrintStickerDialog: React.FC<PrintStickerDialogProps> = ({ open, assetIds, onClose }) => {
  const { showToast } = useToast();
  const [selectedTemplate, setSelectedTemplate] = useState<TemplateOption | null>(null);
  const [copies, setCopies] = useState(1);
  const [isPrinting, setIsPrinting] = useState(false);

  const { data: templatesData } = useGetAssetTagTemplatesQuery(
    { page: 1, limit: 100 },
    { skip: !open }
  );

  const options = useMemo<TemplateOption[]>(
    () =>
      ((templatesData?.results ?? []) as AssetTagTemplate[]).map((t) => ({
        id: t.id,
        label: `${t.name} (${t.template_type_display ?? "—"})`,
      })),
    [templatesData]
  );

  const handleClose = () => {
    if (isPrinting) return;
    setSelectedTemplate(null);
    setCopies(1);
    onClose();
  };

  const handleConfirmPrint = async () => {
    if (!selectedTemplate || assetIds.length === 0) return;
    setIsPrinting(true);
    try {
      const response = await api.post(
        '/asset-tag-template/print/',
        { asset_ids: assetIds, template_id: selectedTemplate.id, copies },
        { responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(
        new Blob([response.data], { type: 'application/pdf' })
      );
      window.open(url, '_blank');
      handleClose();
    } catch (err) {
      console.error(err);
      showToast('Failed to generate sticker PDF', 'error');
    } finally {
      setIsPrinting(false);
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="xs" fullWidth>
      <DialogTitle>Generate Sticker</DialogTitle>
      <DialogContent>
        <Autocomplete
          options={options}
          value={selectedTemplate}
          onChange={(_e, val) => setSelectedTemplate(val)}
          getOptionLabel={(o) => o.label}
          isOptionEqualToValue={(o, v) => o.id === v.id}
          noOptionsText="No templates available"
          renderInput={(params) => (
            <TextField {...params} label="Template" fullWidth sx={{ mt: 1 }} />
          )}
        />
        <TextField
          fullWidth
          label="Number of Copies"
          type="number"
          value={copies}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
            setCopies(Math.max(1, Math.min(100, Number(e.target.value))))
          }
          inputProps={{ min: 1, max: 100 }}
          sx={{ mt: 2 }}
        />
      </DialogContent>
      <DialogActions>
        <Button onClick={handleClose} disabled={isPrinting}>
          Cancel
        </Button>
        <Button
          variant="contained"
          onClick={handleConfirmPrint}
          disabled={!selectedTemplate || isPrinting}
        >
          {isPrinting ? <CircularProgress size={20} /> : 'Generate Sticker'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default PrintStickerDialog;
