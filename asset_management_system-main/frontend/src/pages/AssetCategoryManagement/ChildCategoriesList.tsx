import React from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  IconButton,
  Tooltip,
  Box,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import Images from '@/assets/Images';
import { AssetCategory } from '../../types/asset.types';

interface ChildCategoriesListProps {
  categories: AssetCategory[];
}

const ChildCategoriesList: React.FC<ChildCategoriesListProps> = ({ categories }) => {
  const navigate = useNavigate();

  const handleViewCategory = (categoryId: string) => {
    navigate(`/asset-categories/${categoryId}`);
  };

  return (
    <div className="row_table_container">
      <Table sx={{ minWidth: 650 }} aria-label="child categories table">
        <TableHead>
          <TableRow>
            <TableCell>Name</TableCell>
            <TableCell>Description</TableCell>
            <TableCell>Child Categories</TableCell>
            <TableCell
              align="right"
              className="sticky-column-right sticky-header-cell"
              sx={{ minWidth: '200px', width: '200px' }}
            >
              Actions
            </TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {categories.map((category) => (
            <TableRow key={category.id}>
              <TableCell>{category.name}</TableCell>
              <TableCell>{category.description || '--'}</TableCell>
              <TableCell>{category.child_count || 0}</TableCell>
              <TableCell
                align="right"
                className="sticky-column-right"
                sx={{
                  whiteSpace: 'nowrap',
                  minWidth: '200px',
                  width: '200px'
                }}
              >
                <Tooltip title="View Details">
                  <IconButton size="small" onClick={() => handleViewCategory(category.id)}>
                    <img src={Images.VIEW} alt="View" width="22" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Edit">
                  <IconButton size="small" onClick={() => navigate(`/asset-categories/${category.id}/edit`)}>
                    <img src={Images.EDIT} alt="Edit" width="22" />
                  </IconButton>
                </Tooltip>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

export default ChildCategoriesList;