import { Table, TableBody, TableCell, TableHead, TableRow, IconButton } from "@mui/material";
import { InsertDriveFile } from "@mui/icons-material";
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { downloadDocument } from "@/services/documentService";
import { DocumentDetail } from "@/services/assetTransferService";
import { UserDropDown } from "@/types/user.types";
import { useGetCurrentUserQuery } from "@/store/api/userApi";

function createData(
  transferDate: string,
  transferFrom: string,
  transferTo: string,
  department: string,
  assignedTo: string,
  cost: number,
  reason: string,
  documents_detail: DocumentDetail[]
) {
  return { transferDate, transferFrom, transferTo, department, assignedTo, cost, reason, documents_detail };
}

interface Transfer {
  id: string;
  transfer_date: string;
  from_location_detail: { id: string; name: string };
  to_location_detail: { id: string; name: string };
  department_detail: { id: string; name: string };
  assigned_to_detail: UserDropDown;
  documents_detail: DocumentDetail[];
  transfer_cost: string | number | null;
  reason: string;
}

interface TransferHistoryProps {
  transferHistory?: Transfer[];
}

const parseCostValue = (value: string | number | null | undefined): number => {
  if (value === null || value === undefined || value === '') {
    return 0;
  }

  if (typeof value === 'number') {
    return Math.round(value * 100) / 100;
  }

  // Parse string value
  const strValue = String(value).trim();
  
  // Remove any currency symbols and whitespace, but preserve dots, commas, and minus sign
  const cleaned = strValue.replace(/[^\d.,\-]/g, '');
  
  // Detect format based on locale and position of separators
  // The last separator is typically the decimal separator
  const lastDotIndex = cleaned.lastIndexOf('.');
  const lastCommaIndex = cleaned.lastIndexOf(',');
  
  let numberStr = cleaned;
  
  // Determine which separator is the decimal separator
  if (lastDotIndex > lastCommaIndex) {
    // Last separator is dot (US/ISO format) - remove commas, keep dot as decimal
    numberStr = cleaned.replace(/,/g, '');
  } else if (lastCommaIndex > lastDotIndex) {
    // Last separator is comma (European format) - remove dots, replace comma with dot
    numberStr = cleaned.replace(/\./g, '').replace(/,/g, '.');
  } else if (lastDotIndex > -1) {
    // Only dots present - remove all except the last one
    numberStr = cleaned.replace(/\./g, '');
    numberStr = numberStr.slice(0, -1) + '.' + cleaned[cleaned.length - 1];
  }
  
  const parsed = parseFloat(numberStr);
  return isNaN(parsed) ? 0 : Math.round(parsed * 100) / 100;
};

function TransferHistory({ transferHistory = [] }: TransferHistoryProps) {
  // Get user data to access company currency settings
  const userdata = useGetCurrentUserQuery();
  const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
  const currencyLocale = 'en-' + currencyCode.slice(0, 2) || 'en-US';

  const formatDate = (dateString: string | null) => {
    if (!dateString) return "-";
    return formatDateUtil(dateString, "dd MMMM yyyy", "-");
  };

  const getFullName = (user?: { first_name?: string; last_name?: string }) => {
    if (!user) return "--";
    const fullName = `${user.first_name || ""} ${user.last_name || ""}`.trim();
    return fullName || "--";
  };

  /**
   * Format currency using company settings and proper locale mapping.
   * Uses Intl.NumberFormat directly for consistency with other components
   * in the codebase (DepreciationEnhanced, DisposalIntegration, etc.)
   */
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat(currencyLocale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  };

  const rows = transferHistory.map((transfer) =>
    createData(
      formatDate(transfer.transfer_date),
      transfer.from_location_detail.name,
      transfer.to_location_detail.name,
      transfer.department_detail?.name || "--",
      transfer.assigned_to_detail?.name || "--",
      parseCostValue(transfer.transfer_cost),
      transfer.reason || "--",
      transfer.documents_detail
    )
  );

  return (
    <section className="table_container" style={{ overflowX: 'auto' }}>
      <Table sx={{ minWidth: 1600 }} aria-label="simple table">
        <TableHead>
          <TableRow>
            <TableCell sx={{ width: '180px' }}>Date</TableCell>
            <TableCell sx={{ width: '220px' }}>Transfer From</TableCell>
            <TableCell sx={{ width: '220px' }}>Transfer To</TableCell>
            <TableCell sx={{ width: '200px' }}>Department</TableCell>
            <TableCell sx={{ width: '200px' }}>Assigned To</TableCell>
            <TableCell sx={{ width: '180px', textAlign: 'right' }}>Cost</TableCell>
            <TableCell sx={{ width: '200px' }}>Reason</TableCell>
            <TableCell sx={{ width: '200px' }}>Documents</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.length === 0 ? (
            <TableRow>
              <TableCell colSpan={8} align="center">
                No transfer history available
              </TableCell>
            </TableRow>
          ) : (
            rows.map((row, index) => (
              <TableRow key={`${row.transferDate}-${index}`}>
                <TableCell>{row.transferDate}</TableCell>
                <TableCell>{row.transferFrom}</TableCell>
                <TableCell>{row.transferTo}</TableCell>
                <TableCell>{row.department}</TableCell>
                <TableCell>{row.assignedTo}</TableCell>
                <TableCell sx={{ textAlign: "right" }}>{formatCurrency(row.cost)}</TableCell>
                <TableCell>{row.reason}</TableCell>
                <TableCell>
                  {row?.documents_detail && Array.isArray(row?.documents_detail) &&
                    row?.documents_detail?.length ? (
                    row.documents_detail.map((doc) => (
                      <IconButton
                        key={doc.id}
                        edge="end"
                        aria-label="download"
                        onClick={() => downloadDocument(doc.id)}
                        size="small"
                      >
                        <InsertDriveFile color="primary" />
                      </IconButton>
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
    </section>
  );
}

export default TransferHistory;
