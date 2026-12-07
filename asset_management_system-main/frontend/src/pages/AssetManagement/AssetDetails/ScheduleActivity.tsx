import { ScheduledActivity } from "@/store/api/assetApi";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";

export interface ScheduledActivitiesProps {
  scheduled_activities: ScheduledActivity[];
}

function ScheduleActivity({scheduled_activities = []}: ScheduledActivitiesProps) {
  

  return (
    <section className="table_container">
        <Table sx={{ minWidth: 650 }} aria-label="scheduled_activities_table">
          <TableHead>
            <TableRow>
              <TableCell>Schedule Activity ID</TableCell>
              <TableCell>Activity Type</TableCell>
              <TableCell>User Group</TableCell>
              <TableCell>Activity executed by</TableCell>
              <TableCell>Activity Date</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            { scheduled_activities.length === 0 ? ( 
            <TableRow>
              <TableCell colSpan={8} align="center">
                No Schedule Activities found
              </TableCell>
            </TableRow>
            ) : (
            scheduled_activities.map((row) => (
              <TableRow
                key={row?.id}
              >
                <TableCell>
                  {row?.id}
                </TableCell>
                <TableCell>{row?.activity_type || '-'}</TableCell>
                <TableCell>{row?.user_group?.name || '-'}</TableCell>
                <TableCell>{row?.executed_by?.name || '-'}</TableCell>
                <TableCell>{row?.activity_date || '-'}</TableCell>
              </TableRow>
            )))}
          </TableBody>
        </Table>
    </section>
  );
}

export default ScheduleActivity;
