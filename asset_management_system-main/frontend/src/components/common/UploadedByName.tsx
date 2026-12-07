import React from 'react';
import { Typography } from '@mui/material';
import { useGetUserByIdQuery } from '@/store/api/userApi';

interface UploadedByNameProps {
  userId: string;
}

const UploadedByNameComponent: React.FC<UploadedByNameProps> = ({ userId }) => {
  const { data, isFetching } = useGetUserByIdQuery(userId, {
    skip: !userId,
  });

  if (isFetching) {
    return <span>Loading...</span>;
  }

  const displayName =
    data?.first_name || data?.last_name
      ? `${data.first_name ?? ''} ${data.last_name ?? ''}`.trim()
      : data?.username || 'Unknown User';

  return (
    <Typography component="span" variant="body2">
      {displayName}
    </Typography>
  );
};

export const UploadedByName = React.memo(UploadedByNameComponent);
