import React from 'react';
import { FormControl, FormHelperText, Typography } from '@mui/material';
import AutoCompleteSelect from '../../common/AutoCompleteSelect/AutoCompleteSelect';
import { CustomFieldRendererProps, CFFieldType, RenderType, ListMasterOption } from '../../../types/customForms.types';
import { useGetListMasterOptionsDropdownPaginatedQuery } from '../../../store/api/customFormsApi';
import { useDebounce } from '../../../hooks/useDebounce';

const DropdownField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  // Type guard to check if field has list_master_id (CustomFieldWithOptions)
  const hasListMasterId = 'list_master_id' in field;
  const hasListMaster = 'list_master' in field;

  const listMasterId = hasListMasterId ? field.list_master_id : (hasListMaster ? field.list_master : null);

  const [optionsState, setOptionsState] = React.useState({
    search: '',
    page: 1,
    data: [] as ListMasterOption[],
    hasMore: true,
  });

  const debouncedSearch = useDebounce(optionsState.search, 300);

  const { data: listOptionsResponse, isLoading, isFetching } = useGetListMasterOptionsDropdownPaginatedQuery(
    {
      listMasterId: listMasterId || '',
      page: optionsState.page,
      limit: 25,
      search: debouncedSearch || undefined,
    },
    { skip: !listMasterId }
  );

  React.useEffect(() => {
    if (!listOptionsResponse?.results) return;

    setOptionsState((prev) => ({
      ...prev,
      data: prev.page === 1 ? listOptionsResponse.results : [...prev.data, ...listOptionsResponse.results],
      hasMore: !!listOptionsResponse.next,
    }));
  }, [listOptionsResponse]);

  const handleSearchChange = (searchValue: string) => {
    setOptionsState({
      search: searchValue,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleScrollEnd = () => {
    if (optionsState.hasMore && !isLoading && !isFetching) {
      setOptionsState((prev) => ({ ...prev, page: prev.page + 1 }));
    }
  };

  const options = React.useMemo(() => {
    return optionsState.data.map(option => ({
      label: option.label,
      value: option.id,
    }));
  }, [optionsState.data]);

  const isMultiple = field.field_type === CFFieldType.MULTI_CHOICES;

  const handleChange = (selectedValue: string | string[]) => {
    onChange(selectedValue);
  };

  if (!listMasterId) {
    return (
      <FormControl fullWidth margin="normal" error={!!error}>
        <Typography color="error">No list master configured for this field</Typography>
        {error && <FormHelperText>{error}</FormHelperText>}
      </FormControl>
    );
  }

  return (
    <FormControl fullWidth margin="normal" error={!!error}>
      <Typography variant="subtitle2" gutterBottom>
        {field.label}
        {field.is_mandatory && ' *'}
      </Typography>
      <AutoCompleteSelect
        options={options}
        value={value || (isMultiple ? [] : '')}
        onChange={handleChange}
        placeholder={`Select ${field.label}`}
        loading={isLoading || isFetching}
        disabled={disabled}
        multiple={isMultiple}
        fullwidth
        searchable
        searchValue={optionsState.search}
        onSearchChange={handleSearchChange}
        onScrollEnd={handleScrollEnd}
      />
      {(error || field.hint_text) && (
        <FormHelperText>{error || field.hint_text}</FormHelperText>
      )}
    </FormControl>
  );
};

export default DropdownField;