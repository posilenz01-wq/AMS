import React from 'react';
import { AssetStatusForm } from '../../components/assetStatuses';

const AssetStatusCreatePage: React.FC = () => {
  return <AssetStatusForm isEdit={false} />;
};

export default AssetStatusCreatePage;