import React, { useCallback, useMemo } from 'react';
import {
  Box,
  CircularProgress,
  Alert,
  Link,
  useTheme,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { CostTemplate } from '../../../types/schedule.types';
import { useListUsersQuery } from '@/store/api/userApi';
import Images from '@/assets/Images';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

interface CostTemplateDetailProps {
  costTemplate: CostTemplate | null;
  loading: boolean;
  error: string | null;
}

const CostTemplateDetail: React.FC<CostTemplateDetailProps> = ({
  costTemplate,
  loading,
  error,
}) => {
  const navigate = useNavigate();
  const theme = useTheme();
  
  // Auto pagination navigation for returning to cost templates with preserved state
  const { backToListing } = useCompletePaginationNavigation(navigate, '/cost-templates');

  const {data: users, isLoading} = useListUsersQuery({
    invitation_status: 'all',
    page: 1,
    limit: 25,
  });

  const userMap = useMemo(() => {
    const map: Record<string, string> = {};
    if (users?.results?.length) {
      users.results.forEach((u) => {
        map[u.id] = `${u.first_name || ''} ${u.last_name || ''}`.trim() || 'Unknown User';
      });
    }
    return map;
  }, [users]);

  const getCreatedUser = useCallback(
    (id: string) => userMap[id] || '--',
    [userMap]
  );

  const handleBack = () => {
    backToListing();
  };

  // Loading state
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Cost Template View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Cost Template View
        </h3>
        <Alert severity="error">
          {error || 'Cost template not found. The template may not exist or you may not have permission to view it.'}
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBack} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Cost Template View
      </h3>
      

      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.assetDetWrapper}`}>
            <div className={`${styles.assetDetContainer} bordered r10`}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <h4>
                  {costTemplate?.name || "N/A"}
                </h4>
              </div>

              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Template Name</label>
                    <h5 className="body1">
                      {costTemplate?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Items Count</label>
                    <h5 className="body1">
                      {costTemplate?.item_count || (costTemplate?.items && costTemplate?.items?.length) || 0}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {!costTemplate?.created_by ? (
                        '--'
                      ) : isLoading ? (
                        'Loading...'
                      ) : (
                        costTemplate.created_by_detail?.name || getCreatedUser(costTemplate.created_by)
                      )}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {costTemplate?.created_at ? new Date(costTemplate?.created_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {costTemplate?.updated_by_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {costTemplate?.updated_at ? new Date(costTemplate.updated_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                </div>
              </section>

              {/* Cost Items Section */}
              <section className="pb_30 pt_30">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Cost Items
                </h4>
                {costTemplate?.items && costTemplate?.items?.length > 0 ? (
                  <div className="d_flex wrap">
                    {costTemplate.items
                      .slice() // Create a copy to avoid mutating the original array
                      .sort((a, b) => a.display_order - b.display_order)
                      .map((item, index) => (
                        <div key={item.id || index} className="col_100 mt_10 mb_10">
                          <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            padding: '12px',
                            border: '1px solid #e0e0e0',
                            borderRadius: '4px',
                            backgroundColor: '#f9f9f9',
                            marginBottom: '8px'
                          }}>
                            <div style={{
                              width: '24px',
                              height: '24px',
                              borderRadius: '50%',
                              backgroundColor: theme.palette.primary.main,
                              color: 'white',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              fontWeight: 'bold',
                              fontSize: '12px',
                              marginRight: '12px',
                              flexShrink: 0
                            }}>
                              {item.display_order + 1}
                            </div>
                            <div style={{ flex: 1 }}>
                              <h5 className="body1" style={{ margin: 0 }}>
                                {item.label}
                                {item.is_mandatory && <span style={{ color: 'red', marginLeft: '4px' }}>*</span>}
                              </h5>
                            </div>
                          </div>
                        </div>
                      ))}
                  </div>
                ) : (
                  <div className="d_flex wrap">
                    <div className="col_100 mt_10 mb_10">
                      <h5 className="body1" style={{ color: '#666', fontStyle: 'italic' }}>
                        No cost items found
                      </h5>
                    </div>
                  </div>
                )}
              </section>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CostTemplateDetail;