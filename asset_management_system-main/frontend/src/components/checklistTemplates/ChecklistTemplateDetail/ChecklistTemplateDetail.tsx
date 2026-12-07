import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  CircularProgress,
  Alert,
  Link,
  useTheme,
} from '@mui/material';
import { ChecklistTemplate } from '../../../types/schedule.types';
import scheduleService from '../../../services/scheduleService';
import Images from '@/assets/Images';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

const ChecklistTemplateDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [template, setTemplate] = useState<ChecklistTemplate | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const theme = useTheme();
  // Auto pagination navigation for return to listing
  const { backToListing } = useAutoPaginationNavigation(navigate, '/checklist-templates');

  useEffect(() => {
    if (id) {
      loadChecklistTemplate(id);
    }
  }, [id]);

  const loadChecklistTemplate = async (templateId: string) => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await scheduleService.getChecklistTemplateById(templateId);
      setTemplate(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load checklist template');
      console.error('Error loading checklist template:', err);
    } finally {
      setLoading(false);
    }
  };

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
          Checklist Template View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (error || !template) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Checklist Template View
        </h3>
        <Alert severity="error">
          {error || 'Checklist template not found. The template may not exist or you may not have permission to view it.'}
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
        Checklist Template View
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
                  {template.name}
                </h4>
              </div>

              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Template Name</label>
                    <h5 className="body1">
                      {template.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Items Count</label>
                    <h5 className="body1">
                      {template.item_count || (template.items && template.items.length) || 0}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Usage</label>
                    <h5 className="body1">
                      Used in {template.schedule_count || 0} schedule(s)
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {template.created_by_detail?.name || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {template.created_at ? new Date(template.created_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {template.updated_at ? new Date(template.updated_at).toLocaleString() : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">
                      {template.updated_by_detail?.name || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              {/* Checklist Items Section */}
              <section className="pb_30 pt_30">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Checklist Items
                </h4>
                {template.items && template.items.length > 0 ? (
                  <div className="d_flex wrap">
                    {template.items.map((item, index) => (
                      <div key={item.id || index} className="col_100 mt_10 mb_10">
                        <div style={{
                          display: 'flex',
                          alignItems: 'flex-start',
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
                            {index + 1}
                          </div>
                          <div style={{ flex: 1 }}>
                            <h5 className="body1" style={{ margin: 0 }}>
                              {item.question}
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
                        No checklist items found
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

export default ChecklistTemplateDetail;