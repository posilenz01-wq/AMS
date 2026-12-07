import React from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Table, 
  TableBody, 
  TableCell, 
  TableContainer, 
  TableHead, 
  TableRow,
  Paper,
  IconButton,
  Tooltip,
  Chip
} from '@mui/material';
import { 
  Visibility as VisibilityIcon,
  Edit as EditIcon
} from '@mui/icons-material';
import { Asset } from '../../types/asset.types';
import styles from './SupplierDetail.module.scss';

interface SupplierAssetsListProps {
  assets: Asset[];
}

const SupplierAssetsList: React.FC<SupplierAssetsListProps> = ({ assets }) => {
  const navigate = useNavigate();

  const handleViewAsset = (id: string) => {
    navigate(`/assets/${id}`);
  };

  const handleEditAsset = (id: string) => {
    navigate(`/assets/${id}/edit`);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'success';
      case 'inactive':
        return 'error';
      case 'maintenance':
        return 'warning';
      case 'disposed':
        return 'error';
      default:
        return 'primary';
    }
  };

  return (
    <TableContainer component={Paper} elevation={0} className="tableContainer">
      <Table aria-label="supplier assets table" className={styles.supplierAssetsTable}>
        <TableHead>
          <TableRow>
            <TableCell>Asset Name</TableCell>
            <TableCell>Category</TableCell>
            <TableCell>Location</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Purchase Date</TableCell>
            <TableCell>Cost</TableCell>
            <TableCell>Actions</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {assets.map((asset) => (
            <TableRow key={asset.id}>
              <TableCell className={styles.nameCell}>{asset.name}</TableCell>
              <TableCell>{asset.category}</TableCell>
              <TableCell>{asset.location}</TableCell>
              <TableCell>
                <Chip 
                  label={asset.status} 
                  color={getStatusColor(asset.status) as any}
                  size="small"
                  variant="outlined"
                />
              </TableCell>
              <TableCell>
                {asset.purchase_date 
                  ? new Date(asset.purchase_date).toLocaleDateString('en-US') 
                  : '--'}
              </TableCell>
              <TableCell>
                {typeof asset.cost === 'number' 
                  ? `$${asset.cost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` 
                  : '--'}
              </TableCell>
              <TableCell>
                <Tooltip title="View Details">
                  <IconButton 
                    size="small" 
                    color="primary" 
                    onClick={() => handleViewAsset(asset.id)}
                    className={styles.actionButton}
                  >
                    <VisibilityIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Edit">
                  <IconButton 
                    size="small" 
                    color="primary" 
                    onClick={() => handleEditAsset(asset.id)}
                    className={styles.actionButton}
                  >
                    <EditIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
};

export default SupplierAssetsList;