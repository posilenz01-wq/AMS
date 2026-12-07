import { AuditTask } from "@/store/api/assetApi";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";

interface AuditTasksProps {
  audit_requests: AuditTask[];
}

function AuditTasks({audit_requests = []}: AuditTasksProps) {
  

  return (
    <section className="table_container">
        <Table sx={{ minWidth: 650 }} aria-label="Audit_task_table">
          <TableHead>
            <TableRow>
              <TableCell>Audit Task ID</TableCell>
              <TableCell>Audited By</TableCell>
              <TableCell>Audit Start Date</TableCell>
              <TableCell>Audit End Date</TableCell>
              <TableCell>Audit Outcome</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            { audit_requests.length === 0 ? ( 
            <TableRow>
              <TableCell colSpan={8} align="center">
                No Audit Tasks found
              </TableCell>
            </TableRow>
            ) : (
            audit_requests.map((row) => (
              <TableRow
                key={row?.id}
              >
                <TableCell>
                  {row?.id}
                </TableCell>
                <TableCell>{row?.audited_by?.name || '-'}</TableCell>
                <TableCell>{row?.start_date || '-'}</TableCell>
                <TableCell>{row?.end_date || '-'}</TableCell>
                <TableCell>{row?.status || '-'}</TableCell>
              </TableRow>
            )))}
          </TableBody>
        </Table>
    </section>
  );
}

export default AuditTasks;
