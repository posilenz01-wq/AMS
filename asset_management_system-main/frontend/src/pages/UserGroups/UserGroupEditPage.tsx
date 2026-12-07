import React from 'react';
import UserGroupForm from '../../components/userGroups/UserGroupForm';

const UserGroupEditPage: React.FC = () => {
  return <UserGroupForm isEdit={true} />;
};

export default UserGroupEditPage;