import { DocumentDetail } from '@/services/assetTransferService';
import { viewDocumentInline } from '@/services/documentService';
import type { VendorDetail, Warranty } from '@/store/api/assetApi';
import { InsertDriveFile } from '@mui/icons-material';
import {
  Box,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tooltip,
} from '@mui/material';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { useCallback, useEffect, useState } from 'react';

function createData(
  warrantyFrom: string,
  warrantyTo: string,
  amc_vendor_detail: VendorDetail | null,
  warranty_vendor_detail: VendorDetail | null,
  insurance_start_date: string,
  insurance_end_date: string,
  amc_start_date: string,
  amc_end_date: string,
  documents_detail: DocumentDetail[],
) {
  return { warrantyFrom, warrantyTo, amc_vendor_detail, warranty_vendor_detail, insurance_start_date, insurance_end_date, amc_start_date, amc_end_date, documents_detail };
}

interface WarrantyDetailsProps {
  warrantyDetails?: Warranty[];
}
const DEFAULT_FOOTER_HEIGHT = 48;

function WarrantyDetails({ warrantyDetails = [] }: WarrantyDetailsProps) {

  const [footerHeight, setFooterHeight] = useState(DEFAULT_FOOTER_HEIGHT);

  const recalcFooterHeight = useCallback(() => {
    const footer = document.getElementById('app-footer');
    setFooterHeight(footer?.getBoundingClientRect().height ?? DEFAULT_FOOTER_HEIGHT);
  }, []);

  useEffect(() => {
    recalcFooterHeight();

    const footer = document.getElementById('app-footer');
    const resizeObserver = new ResizeObserver(() => recalcFooterHeight());
    if (footer) resizeObserver.observe(footer);

    window.addEventListener('resize', recalcFooterHeight);

    return () => {
      resizeObserver.disconnect();
      window.removeEventListener('resize', recalcFooterHeight);
    };
  }, [recalcFooterHeight]);

  const formatDate = (dateString: string | null) => {
    if (!dateString) return "-";
    return formatDateUtil(dateString, "dd MMMM yyyy", "-");
  };

  const rows = warrantyDetails.map((warranty) =>
    createData(
      formatDate(warranty.warranty_from),
      formatDate(warranty.warranty_to),
      warranty.amc_vendor_detail ?? null,
      warranty.warranty_vendor_detail ?? null,
      formatDate(warranty.insurance_start_date),
      formatDate(warranty.insurance_end_date),
      formatDate(warranty.amc_start_date),
      formatDate(warranty.amc_end_date),
      warranty.documents_detail ?? []
    )
  );

  return (
    <Box
      className="table_container"
      sx={{
        overflow: 'auto',
        maxHeight: `calc(100vh - 220px - ${footerHeight}px - 8px)`,
      }}
    >
      <Table sx={{ minWidth: 1400 }} aria-label="simple table" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell sx={{ width: '200px' }}>Warranty From</TableCell>
            <TableCell sx={{ width: '200px' }}>Warranty To</TableCell>
            <TableCell sx={{ width: '220px' }}>AMC Vendor</TableCell>
            <TableCell sx={{ width: '220px' }}>Warranty Vendor</TableCell>
            <TableCell sx={{ width: '230px' }}>Insurance Start Date</TableCell>
            <TableCell sx={{ width: '230px' }}>Insurance End Date</TableCell>
            <TableCell sx={{ width: '180px' }}>AMC Start Date</TableCell>
            <TableCell sx={{ width: '180px' }}>AMC End Date</TableCell>
            <TableCell>Documents</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.length === 0 ? (
            <TableRow>
              <TableCell colSpan={9} align="center">
                No warranty details available
              </TableCell>
            </TableRow>
          ) : (
            rows.map((row, idx) => (
              <TableRow key={idx}>
                <TableCell>{row.warrantyFrom || '-'}</TableCell>
                <TableCell>{row.warrantyTo || '-'}</TableCell>
                <TableCell>{row.amc_vendor_detail?.name || '-'}</TableCell>
                <TableCell>{row.warranty_vendor_detail?.name || '-'}</TableCell>
                <TableCell>{row.insurance_start_date || '-'}</TableCell>
                <TableCell>{row.insurance_end_date || '-'}</TableCell>
                <TableCell>{row.amc_start_date || '-'}</TableCell>
                <TableCell>{row.amc_end_date || '-'}</TableCell>
                <TableCell>
                  {row?.documents_detail && Array.isArray(row?.documents_detail) &&
                      row?.documents_detail?.length ? (
                      row.documents_detail.map((doc) => (
                        <Tooltip title={`View- ${doc?.filename}`} key={doc.id}>
                          <IconButton
                            key={doc.id}
                            edge="end"
                            aria-label="view-document"
                            onClick={() => viewDocumentInline(doc.id)}
                            size="small"
                          >
                            <InsertDriveFile color="primary" />
                          </IconButton>
                        </Tooltip>
                      ))
                    ) : (
                      "N/A"
                    )}
                </TableCell>
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>
    </Box>
  );
}

export default WarrantyDetails;
