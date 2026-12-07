import Images from '@/assets/Images';
import {
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tooltip,
} from '@mui/material';

function createData(type: string, tags: string, document: string) {
  return { type, tags, document };
}

const rows = [
  createData('Registration', 'IMAGE', 'document-1.pdf'),
  createData('Insurance', 'LOADING', 'document-2.pdf'),
];

function DocumentList() {
  return (
    <div className='row_table_container'>
      <Table sx={{ minWidth: 650 }} aria-label="simple table">
        <TableHead>
          <TableRow>
            <TableCell>Document Type</TableCell>
            <TableCell>Document Tags</TableCell>
            <TableCell>Document</TableCell>
            <TableCell></TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row.type}>
              <TableCell>{row.type}</TableCell>
              <TableCell><span className='active_chips_bg'>{row.tags}</span></TableCell>
              <TableCell><span className='text_primary'>{row.document}</span></TableCell>
              <TableCell width="150">
                <Tooltip title="View Details">
                  <IconButton color="primary" size="small">
                    <img src={Images.VIEW} alt="View" width="22" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Download">
                  <IconButton color="secondary" size="small">
                    <img src={Images.DOWNLOAD} alt="Download" width="20" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Print">
                  <IconButton color="error" size="small">
                    <img src={Images.PRINT} alt="Print" width="22" />
                  </IconButton>
                </Tooltip>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export default DocumentList;
