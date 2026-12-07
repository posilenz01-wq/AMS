import React from 'react';
import AssetCategoryForm from '../../components/assetCategories/AssetCategoryForm';

const AssetCategoryCreate: React.FC = () => {
  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Create Asset Category</h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <AssetCategoryForm isEdit={false} />
        </div>
      </div>
    </div>
  );
};

export default AssetCategoryCreate;