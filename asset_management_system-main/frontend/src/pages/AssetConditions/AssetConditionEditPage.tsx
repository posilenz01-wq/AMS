import React from 'react';
import { AssetConditionForm } from '../../components/assetConditions';

const AssetConditionEditPage: React.FC = () => {
  return <AssetConditionForm isEdit={true} />;
};

export default AssetConditionEditPage;