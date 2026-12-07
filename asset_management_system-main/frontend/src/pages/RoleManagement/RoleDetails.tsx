import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Link,
  Tab,
  CircularProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from '@mui/material';
import { TabContext, TabList, TabPanel } from '@mui/lab';
import Images from '@/assets/Images';
import styles from './RoleDetails.module.scss';
import { useParams, useNavigate } from 'react-router-dom';
import { useGetRoleDetailQuery } from '../../store/api/roleApi';
import toast from '../../utils/toast';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const RoleDetails: React.FC = () => {
  const { roleId } = useParams<{ roleId: string }>();
  const navigate = useNavigate();
  const [tabValue, setValue] = useState('1');
  
  // Auto pagination navigation for back functionality
  const { backToListing } = useCompletePaginationNavigation(navigate, '/role-management');

  // Fetch role detail data
  const {
    data: roleDetailData,
    isLoading,
    isFetching,
    error: roleError,
  } = useGetRoleDetailQuery(
    { roleId: roleId || '' },
    { skip: !roleId }
  );

  const handleChange = (event: React.SyntheticEvent, newValue: string) => {
    setValue(newValue);
  };

  // Navigate to edit role page
  const handleEdit = () => {
    if (roleId) {
      navigate(`/role-management/edit/${roleId}`);
    }
  };

  // Navigate to view role history
  const handleViewHistory = () => {
    if (roleId) {
      navigate(`/role-management/history/${roleId}`);
    }
  };

  useEffect(() => {
    if (roleError) {
      toast.error('Failed to load role details');
      backToListing();
    }
  }, [roleError, navigate]);

  // Show loading state if role data is being loaded
  if (isFetching || isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <div>Loading...</div>
      </Box>
    );
  }

  // Show error state
  if (!roleDetailData || !roleDetailData.role) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={backToListing} href="#" className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Error
        </h3>
        <div>Failed to load role details</div>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={backToListing} href="#" className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Role View
      </h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">  
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              {/* <li>
                <Button
                  variant="outlined"
                  color="info"
                  onClick={handleViewHistory}
                  className="button button__outlined--secondary"
                >
                  View History
                </Button>
              </li> */}
              {!roleDetailData.role.is_system_role && (
                <li>
                  <Button
                    variant="contained"
                    color="primary"
                    onClick={handleEdit}
                    className="button button__solid--primary"
                  >
                    Edit
                  </Button>
                </li>
              )}
            </ul>
          </div>
        </div>
        <div className="gridWrapper">
          <div className={`${styles.roleDetWrapper}`}>
            <div className={`${styles.roleDetContainer} bordered r10`}>
              <h4>{roleDetailData.role.name}</h4>
              <section className={`border_bottom ${styles.roleBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Type</label>
                    <h5 className="body1">
                      <span
                        className={
                          roleDetailData.role.is_system_role
                            ? 'status_active'
                            : 'status_inactive'
                        }
                      >
                        {roleDetailData.role.is_system_role
                          ? 'System Role'
                          : 'Custom Role'}
                      </span>
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Role Type</label>
                    <h5 className="body1">
                      {roleDetailData.role.role_type || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Company</label>
                    <h5 className="body1">
                      {roleDetailData.company_details?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">User Count</label>
                    <h5 className="body1">
                      {roleDetailData.role.user_count || '0'}
                    </h5>
                  </div>
                </div>
              </section>

              <section>
                <div className="d_flex wrap">
                  <div className="col_100 mt_10 mb_10">
                    <label className="label">Description</label>
                    <h5 className="body1">
                      {roleDetailData.role.description || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {roleDetailData.role.created_at
                        ? new Date(
                            roleDetailData.role.created_at
                          ).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {roleDetailData.role.updated_at
                        ? new Date(
                            roleDetailData.role.updated_at
                          ).toLocaleString()
                        : 'Unknown'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {roleDetailData.role.created_by || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {roleDetailData.role.updated_by || '--'}
                    </h5>
                  </div>
                </div>
              </section>
            </div>

            <section className="tab_container mt_30">
              <TabContext value={tabValue}>
                <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
                  <TabList onChange={handleChange} aria-label="role tabs">
                    <Tab label="Permissions" value="1" />
                    <Tab label="Categories" value="2" />
                    <Tab label="Locations" value="3" />
                    <Tab label="Statuses" value="4" />
                    <Tab label="Departments" value="5" />
                  </TabList>
                </Box>

                <TabPanel value="1">
                  {isFetching || isLoading ? (
                    <Box
                      sx={{ display: 'flex', justifyContent: 'center', p: 3 }}
                    >
                      <CircularProgress />
                    </Box>
                  ) : roleDetailData?.permissions &&
                    roleDetailData.permissions.length > 0 ? (
                    <TableContainer>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>Permission Name</TableCell>
                            <TableCell>Description</TableCell>
                            <TableCell>Action</TableCell>
                            <TableCell>Entity Type</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {roleDetailData.permissions.map((permission) => (
                            <TableRow key={permission?.permission_details?.id}>
                              <TableCell>
                                {permission?.permission_details?.name}
                              </TableCell>
                              <TableCell>
                                {permission?.permission_details?.description ||
                                  '-'}
                              </TableCell>
                              <TableCell>
                                {permission?.permission_details?.action}
                              </TableCell>
                              <TableCell>
                                {permission?.permission_details?.entity_type}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  ) : (
                    <div className="empty_state">
                      <p>No permissions assigned to this role</p>
                    </div>
                  )}
                </TabPanel>

                <TabPanel value="2">
                  {isFetching || isLoading ? (
                    <Box
                      sx={{ display: 'flex', justifyContent: 'center', p: 3 }}
                    >
                      <CircularProgress />
                    </Box>
                  ) : roleDetailData?.categories &&
                    roleDetailData.categories.length > 0 ? (
                    <TableContainer>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>Category Name</TableCell>
                            <TableCell>Parent Category</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {roleDetailData.categories.map((category) => (
                            <TableRow key={category.id}>
                              <TableCell>{category.category_name}</TableCell>
                              <TableCell>{category.parent_category_name || '-'}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  ) : (
                    <div className="empty_state">
                      <p>No categories assigned to this role</p>
                    </div>
                  )}
                </TabPanel>

                <TabPanel value="3">
                  {isFetching || isLoading ? (
                    <Box
                      sx={{ display: 'flex', justifyContent: 'center', p: 3 }}
                    >
                      <CircularProgress />
                    </Box>
                  ) : roleDetailData?.locations &&
                    roleDetailData.locations.length > 0 ? (
                    <TableContainer>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>Location Name</TableCell>
                            <TableCell>Parent Location</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {roleDetailData.locations.map((location) => (
                            <TableRow key={location.id}>
                              <TableCell>{location.location_name}</TableCell>
                              <TableCell>{location.parent_location_name || '-'}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  ) : (
                    <div className="empty_state">
                      <p>No locations assigned to this role</p>
                    </div>
                  )}
                </TabPanel>

                <TabPanel value="4">
                  {isFetching || isLoading ? (
                    <Box
                      sx={{ display: 'flex', justifyContent: 'center', p: 3 }}
                    >
                      <CircularProgress />
                    </Box>
                  ) : roleDetailData?.statuses &&
                    roleDetailData.statuses.length > 0 ? (
                    <TableContainer>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>Status Name</TableCell>
                            <TableCell>Status ID</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {roleDetailData.statuses.map((status) => (
                            <TableRow key={status.id}>
                              <TableCell>{status.status_name}</TableCell>
                              <TableCell>{status.status || '-'}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  ) : (
                    <div className="empty_state">
                      <p>No statuses assigned to this role</p>
                    </div>
                  )}
                </TabPanel>

                <TabPanel value="5">
                  {isFetching || isLoading ? (
                    <Box
                      sx={{ display: 'flex', justifyContent: 'center', p: 3 }}
                    >
                      <CircularProgress />
                    </Box>
                  ) : roleDetailData?.departments &&
                    roleDetailData.departments.length > 0 ? (
                    <TableContainer>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>Department Name</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {roleDetailData.departments.map((dept) => (
                            <TableRow key={dept.id}>
                              <TableCell>{dept.department_name}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  ) : (
                    <div className="empty_state">
                      <p>No departments assigned to this role</p>
                    </div>
                  )}
                </TabPanel>
              </TabContext>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RoleDetails;
