import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
} from '@mui/material';

function createData(name: string, assetTag: string) {
  return { name, assetTag };
}

const rows = [createData('CMMS', 'ID-12345'), createData('Sap', 'ID-54321')];

function FarEamIntegration() {
  return (
    <>
      <Table sx={{ minWidth: 650 }} aria-label="simple table">
        <TableHead>
          <TableRow>
            <TableCell>FAR/EAM System</TableCell>
            <TableCell>Asset Tag in that System</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row.name}>
              <TableCell>{row.name}</TableCell>
              <TableCell>{row.assetTag}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </>
  );
}

export default FarEamIntegration;
