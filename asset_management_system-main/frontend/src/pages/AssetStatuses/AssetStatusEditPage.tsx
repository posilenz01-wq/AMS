import React from 'react';
import { AssetStatusForm } from '../../components/assetStatuses';

const AssetStatusEditPage: React.FC = () => {
  return <AssetStatusForm isEdit={true} />;
};

export default AssetStatusEditPage;