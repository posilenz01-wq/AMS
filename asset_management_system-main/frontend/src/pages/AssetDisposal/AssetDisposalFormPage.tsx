import React from 'react';
import { useNavigate } from 'react-router-dom';
import AssetDisposalForm from '../../components/asset-disposal/AssetDisposalForm';
import { DisposalRequest } from '../../services/assetDisposalService';

const AssetDisposalFormPage: React.FC = () => {
  const navigate = useNavigate();

  const handleSuccess = (_result: DisposalRequest) => {
    navigate('/asset-disposal');
  };

  return (
    <div className="appWrapper">
      <AssetDisposalForm 
        onSuccess={handleSuccess} 
        maxAssets={1}
      />
    </div>
  );
};

export default AssetDisposalFormPage;
