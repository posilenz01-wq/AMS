import {
  Alert,
  Box,
  Chip,
  CircularProgress,
} from '@mui/material';
import React from 'react';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { useGetWorkflowTemplateRolesQuery } from '../../../store/api/roleApi';
import { useGetWorkflowEntitiesQuery } from '../../../store/api/workflowEntityApi';
import { useGetWorkflowEventsQuery } from '../../../store/api/workflowEventApi';
import { WorkflowTemplate } from '../../../store/api/workflowTemplateApi';
import { formatDate } from '../../../utils/formatters';

interface WorkflowTemplateDetailProps {
  template: WorkflowTemplate;
  isLoading?: boolean;
  error?: unknown;
}

const WorkflowTemplateDetail: React.FC<WorkflowTemplateDetailProps> = ({
  template,
  isLoading = false,
  error = null
}) => {
  // Fetch related data
  const { data: entities, isLoading: isLoadingEntity } = useGetWorkflowEntitiesQuery(
    undefined,
    { skip: !template.entity_type }
  );
  
  const { data: events, isLoading: isLoadingEvent } = useGetWorkflowEventsQuery(
    undefined,
    { skip: !template.event_type }
  );
  
  const { data: assignedRoles, isLoading: isLoadingRoles } = useGetWorkflowTemplateRolesQuery(
    template.id,
    { skip: !template.id }
  );

  const entityMap = React.useMemo(() => {
    if (!entities) return new Map();
    return new Map(entities.map(entity => [entity.value, entity.label]));
  }, [entities]);
  
  const eventMap = React.useMemo(() => {
    if (!events) return new Map();
    return new Map(events.map(event => [event.value, event.label]));
  }, [events]);

  // Loading state
  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  // Error state
  if (error || !template) {
    return (
      <Alert severity="error">
        Error loading workflow template details. The template may not exist or you may not have permission to view it.
      </Alert>
    );
  }

  return (
    <>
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
                <h4>{template.name}</h4>
              </div>

              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Description</label>
                    <h5 className="body1">
                      {template.description || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Entity Type</label>
                    <h5 className="body1">
                      {isLoadingEntity ? (
                        <CircularProgress size={20} />
                      ) : entities ? (
                        <Chip
                          label={entityMap.get(template.entity_type)}
                          color={
                            entityMap.get(template.entity_type) === 'Location' ? 'primary' :
                            entityMap.get(template.entity_type) === 'Asset' ? 'secondary' :
                            'default'
                          }
                          size="small"
                        />
                      ) : (
                        '--'
                      )}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Event Type</label>
                    <h5 className="body1">
                      {isLoadingEvent ? (
                        <CircularProgress size={20} />
                      ) : events ? (
                        eventMap.get(template.event_type) || '--'
                      ) : (
                        '--'
                      )}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Assigned Roles</label>
                    <h5 className="body1">
                      {isLoadingRoles ? (
                        <CircularProgress size={20} />
                      ) : assignedRoles?.results && Array.isArray(assignedRoles.results) && assignedRoles.results.length > 0 ? (
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                          {assignedRoles.results.map((assignment) => (
                            <Chip
                              key={assignment.id}
                              label={assignment.role_name || 'Unknown Role'}
                              color="primary"
                              size='small'
                              title={assignment.description}
                            />
                          ))}
                        </div>
                      ) : (
                        '--'
                      )}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">
                      {template.created_by_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {formatDate(template.created_at)}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">
                      {formatDate(template.updated_at)}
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

            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default WorkflowTemplateDetail;