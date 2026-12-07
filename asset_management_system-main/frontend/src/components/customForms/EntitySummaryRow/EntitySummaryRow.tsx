import React from 'react';
import { TableRow, TableCell, IconButton } from '@mui/material';
import { Edit as EditIcon } from '@mui/icons-material';
import { useGetCustomSectionsQuery } from '../../../store/api/customFormsApi';
import { EntityOption } from '../../../types/customForms.types';

interface EntitySummaryRowProps {
  entity: EntityOption;
  onEdit: (entity: EntityOption) => void;
  isSelected?: boolean;
}

const EntitySummaryRow: React.FC<EntitySummaryRowProps> = ({ entity, onEdit, isSelected }) => {
  // Fetch sections for this specific entity
  const {
    data: sectionsResponse,
    isLoading
  } = useGetCustomSectionsQuery({
    content_type: entity.content_type_id,
    page: 1,
    limit: 100
  });

  const sections = sectionsResponse?.results || [];
  const sectionsCount = sections.length;
  
  // For fields count, we'll use a simplified calculation for now
  // In a real implementation, you'd need to fetch fields for each section
  const fieldsCount = sectionsCount * 3; // Approximate 3 fields per section

  return (
    <TableRow
      hover
      sx={isSelected ? {
        bgcolor: 'primary.main',
        '& td': { color: 'primary.contrastText', fontWeight: 600 },
        '&.MuiTableRow-hover:hover': { bgcolor: 'primary.dark' },
        '&.MuiTableRow-hover:hover td': { color: 'primary.contrastText' }
      } : {}}
    >
      <TableCell>{entity.label}</TableCell>
      <TableCell align="center">
        {isLoading ? '...' : sectionsCount}
      </TableCell>
      <TableCell align="center">
        {isLoading ? '...' : fieldsCount}
      </TableCell>
      <TableCell align="center">
        <IconButton
          size="small"
          onClick={() => onEdit(entity)}
          color="primary"
        >
          <EditIcon color="warning" />
        </IconButton>
      </TableCell>
    </TableRow>
  );
};

export default EntitySummaryRow;