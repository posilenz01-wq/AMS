import { useGetAssetByIdQuery } from '@/store/api/assetApi';
import React from 'react';
import { useParams } from 'react-router-dom';
import AssetCreate from '../AssetCreate';

const UpdateAsset: React.FC = () => {
  const { id } = useParams();
  const { isLoading, data, isError } = useGetAssetByIdQuery(id!, { skip: !id });

  return (
    <>
      {isLoading && <div>Loading Asset Details..</div>}
      {isError && <div>Failed to load Asset Details.</div>}
      {!isLoading && !isError && data && (
        <AssetCreate assetData={data} edit={true} />
      )}
    </>
  );
};

export default UpdateAsset;
