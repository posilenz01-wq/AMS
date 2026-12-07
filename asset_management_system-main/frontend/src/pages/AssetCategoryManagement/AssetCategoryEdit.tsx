import React from 'react';
import AssetCategoryForm from '../../components/assetCategories/AssetCategoryForm';

const AssetCategoryEdit: React.FC = () => {
  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Edit Asset Category</h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <AssetCategoryForm isEdit={true} />
        </div>
      </div>
    </div>
  );

};

export default AssetCategoryEdit;