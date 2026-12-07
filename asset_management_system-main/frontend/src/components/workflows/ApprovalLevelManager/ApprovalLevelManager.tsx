import React from 'react';
import ApprovalLevelList from '../ApprovalLevelList';
import styles from '../../../pages/AssetManagement/AssetCreate/AssetCreate.module.scss';

interface ApprovalLevelManagerProps {
  workflowTemplateId: string;
  workflowTemplateName?: string;
  workflowTemplateEntityType: string;
  workflowTemplateEventType: string;
}

const ApprovalLevelManager: React.FC<ApprovalLevelManagerProps> = ({
  workflowTemplateId,
  workflowTemplateEntityType,
  workflowTemplateEventType
}) => {
  return (
    <div className={styles.AssetStepsContainer}>
      <ApprovalLevelList
        workflowTemplateId={workflowTemplateId}
        workflowTemplateEntityType={workflowTemplateEntityType}
        workflowTemplateEventType={workflowTemplateEventType}
      />
    </div>
  );
};

export default ApprovalLevelManager;