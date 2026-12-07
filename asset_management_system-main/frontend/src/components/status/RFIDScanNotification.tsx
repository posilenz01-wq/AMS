import React, { useEffect } from 'react';
import { useToast } from '../common/Toast/ToastProvider';

export interface ScanData {
  id: string;
  asset_id?: string;
  asset_name?: string;
  asset_code?: string;
  vehicle_id?: string;
  vehicle_name?: string;
  vehicle_registration?: string;
  reader_id: string;
  reader_name: string;
  reader_type?: string;
  location_id?: string;
  location_name?: string;
  timestamp: string;
  transfer_id?: string;
  transfer_updated?: boolean;
  previous_status?: string;
  new_status?: string;
}

export interface RFIDScanNotificationProps {
  scan: ScanData | null;
  open: boolean;
  onClose: () => void;
  autoHideDuration?: number;
  onViewTransfer?: (transferId: string) => void;
}

const RFIDScanNotification: React.FC<RFIDScanNotificationProps> = ({
  scan,
  open,
  onClose,
  autoHideDuration = 6000,
  onViewTransfer,
}) => {
  const { showToast } = useToast();

  useEffect(() => {
    if (open && scan) {
      const title = scan.asset_name 
        ? `Asset Scanned: ${scan.asset_name}` 
        : scan.vehicle_name 
        ? `Vehicle Scanned: ${scan.vehicle_name}` 
        : 'RFID Scan Detected';
      
      const severity = scan.transfer_updated ? 'success' : 'info';
      showToast(title, severity);
      onClose();
    }
  }, [open, scan, showToast, onClose]);

  return null;
};

export default RFIDScanNotification;