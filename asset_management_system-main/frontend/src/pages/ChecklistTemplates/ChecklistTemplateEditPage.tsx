import React from 'react';
import { useParams } from 'react-router-dom';
import ChecklistTemplateForm from '../../components/checklistTemplates/ChecklistTemplateForm';

const ChecklistTemplateEditPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  
  return <ChecklistTemplateForm mode="edit" templateId={id} />;
};

export default ChecklistTemplateEditPage;