import React, { useState, useEffect } from 'react';
import {
  Box,
  CircularProgress,
  Alert,
  Link,
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { UserGroup } from '../../../types/asset.types';
import userGroupService from '../../../services/userGroupService';
import Images from '@/assets/Images';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const UserGroupDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { backToListing } = useCompletePaginationNavigation(navigate, '/user-groups');
  
  const [userGroup, setUserGroup] = useState<UserGroup | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (id) {
      loadUserGroup(id);
    }
  }, [id]);
  
  const loadUserGroup = async (userGroupId: string) => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await userGroupService.getUserGroupById(userGroupId);
      console.log('User group data:', data);
      setUserGroup(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load user group details');
      console.error('Error loading user group:', err);
    }
  };
  
  const handleBack = () => {
    backToListing(); // Preserves saved state for potential future navigation
  };
 
  // Loading state
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          User Group View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  // Error state
  if (error || !userGroup) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          User Group View
        </h3>
        <Alert severity="error">
          {error || 'User group not found. The user group may not exist or you may not have permission to view it.'}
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
        User Group View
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
                  {userGroup.name}
                </h4>
              </div>

              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Group Name</label>
                    <h5 className="body1">
                      {userGroup.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Type</label>
                    <h5 className="body1">
                      {userGroup.is_external ? 'External Group' : 'Internal Group'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">User Count</label>
                    <h5 className="body1">
                      {userGroup.users_count || userGroup.users_detail?.length || '0'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">
                      {userGroup.description || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {userGroup.created_at ? new Date(userGroup.created_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {userGroup.updated_at ? new Date(userGroup.updated_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {userGroup.created_by ? userGroup.created_by.name : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {userGroup.updated_by ? userGroup.updated_by.name : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Is External</label>
                    <h5 className="body1">{userGroup.is_external ? 'Yes' : 'No'}</h5>
                  </div>
                </div>
              </section>

              {/* Users Section */}
              <section className="pb_30 pt_30">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Group Members ({userGroup.users_detail?.length || 0})
                </h4>
                {userGroup.users_detail && userGroup.users_detail.length > 0 ? (
                  <div className="d_flex wrap">
                    {userGroup.users_detail.map((user, index) => (
                      <div key={user.id || index} className="col_100 mt_10 mb_10">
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
                            backgroundColor: 'theme.palette.primary.main',
                            color: 'white',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontWeight: 'bold',
                            fontSize: '12px',
                            marginRight: '12px',
                            flexShrink: 0
                          }}>
                            {index + 1}
                          </div>
                          <div style={{ flex: 1 }}>
                            <h5 className="body1" style={{ margin: 0, marginBottom: '4px' }}>
                              {user.name}
                            </h5>
                            <div style={{
                              fontSize: '14px',
                              color: '#666'
                            }}>
                              {user.email}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="d_flex wrap">
                    <div className="col_100 mt_10 mb_10">
                      <h5 className="body1" style={{ color: '#666', fontStyle: 'italic' }}>
                        No users assigned to this group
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

export default UserGroupDetail;