import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Box, Link, CircularProgress, Alert } from '@mui/material';
import Images from '@/assets/Images';
import styles from './SupplierDetail.module.scss';
import { Supplier } from '../../types/asset.types';
import assetService from '../../services/assetService';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import Button from '@/components/common/Button/Button';

const SupplierDetail: React.FC = () => {

  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/suppliers'
  );

  const [supplier, setSupplier] = useState<Supplier | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      loadSupplier(id);
    }
  }, [id]);

  const loadSupplier = async (supplierId: string) => {

    try {

      setLoading(true);
      setError(null);

      const data = await assetService.getSupplierById(supplierId);

      if (data && data.id) {
        setSupplier(data);
      } else {
        throw new Error('Invalid supplier data received');
      }

      setLoading(false);

    } catch (err) {

      setLoading(false);
      setError('Failed to load supplier details');
      console.error('Error loading supplier:', err);

    }

  };

  const handleEdit = () => {
    if (id) {
      toEdit(id);
    }
  };

  const handleViewHistory = () => {
    if (id) {
      navigate(`/suppliers/history/${id}`);
    }
  };

  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Supplier View
        </h3>

        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  if (error || !supplier) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Supplier View
        </h3>

        <Alert severity="error">
          Error loading supplier details. Please try again later.
        </Alert>
      </div>
    );
  }

  return (

    <div className="appWrapper">

      <h3 className="pageTitle">
        <Link onClick={() => backToListing()} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Supplier View
      </h3>

      <div className="appGridContainer">

        <div className="gridHeader">

          <div className="gridHeadLeft"></div>

          <div className="gridHeadRight">

            <ul className="iconsList">
              <li>
                <PermissionButton
                  module="supplier"
                  permissionAction="edit"
                  variant="contained"
                  color="primary"
                  onClick={handleEdit}
                  className="button button__solid--primary"
                >
                  Edit
                </PermissionButton>
              </li>
              <li>
                <Button
                  variant="outlined"
                  color="primary"
                  onClick={handleViewHistory}
                  className="button button__outlined--secondary"
                >
                  View History
                </Button>
              </li>
            </ul>

          </div>

        </div>

        <div className="gridWrapper">

          <div className={styles.supplierDetWrapper}>

            <div className={`${styles.supplierDetContainer} bordered r10`}>

              <h4>{supplier.name}</h4>

              <section className={`border_bottom ${styles.supplierBasic}`}>

                <div className="d_flex">

                  <div className="col_33">
                    <label className="label">Supplier Name</label>
                    <h5 className="body1">{supplier.name}</h5>
                  </div>

                  <div className="col_33">
                    <label className="label">Description</label>
                    <h5 className="body1">
                      {supplier.comments || '-'}
                    </h5>
                  </div>

                </div>

              </section>

              <section className="border_bottom pb_30 pt_30">

                <div className="d_flex wrap">

                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {supplier.created_at
                        ? new Date(supplier.created_at).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>

                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {supplier.updated_at
                        ? new Date(supplier.updated_at).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {supplier.created_by_detail?.name || supplier.created_by || 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {supplier.updated_by_detail?.name || supplier.updated_by || 'Unknown'}
                    </h5>
                  </div>

                </div>

              </section>

            </div>

          </div>

        </div>

      </div>

    </div>

  );

};

export default SupplierDetail;