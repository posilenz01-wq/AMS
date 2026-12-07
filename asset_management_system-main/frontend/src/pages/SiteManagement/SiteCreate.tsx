import {
  Box,
  Button,
  Typography,
  TextField,
} from '@mui/material';
import React, {useState, useEffect, useMemo} from 'react';
import { Controller, useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';

import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { useDebounce } from '../../hooks/useDebounce';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

import { useGetCountriesQuery } from '../../store/api/countryApi';
import { useCreateSiteMutation } from '../../store/api/siteApi';
import { useGetStatesQuery } from '../../store/api/stateApi';
import { parseApiError } from '@/utils/apiFieldErrors';

interface SiteFormData {
  name: string;
  address_line1: string;
  address_line2?: string;
  city: string;
  zip_code: string;
  state: string;
  country: string;
}

const SiteCreate: React.FC = () => {
  const navigate = useNavigate();
  
  // Auto pagination navigation
  const { toListing, backToListing } = useAutoPaginationNavigation(navigate, '/sites');

  const {
    control,
    handleSubmit,
    watch,
    setValue,
    setError,
    formState: { errors },
  } = useForm<SiteFormData>({
    defaultValues: {
      name: '',
      address_line1: '',
      address_line2: '',
      city: '',
      zip_code: '',
      state: '',
      country: '',
    },
  });

  const [countryState, setCountryState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const [stState, setStState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedCountrySearch = useDebounce(countryState.search, 300);
  const debouncedStSearch = useDebounce(stState.search, 300);

  const { data: countryData, isLoading: isCountryLoading, isFetching: isCountryFetching } =
    useGetCountriesQuery(
    {
      page: countryState.page,
      dropdown: true,
      limit: 25,
      search: debouncedCountrySearch,
    },
    {
      refetchOnMountOrArgChange: true,
    }
  );

  const selectedCountry = watch('country');

  const { data: stData, isLoading: isStLoading, isFetching: isStFetching } =
    useGetStatesQuery(
    {
      countryId: selectedCountry || '' ,
      page: stState.page,
      dropdown: true,
      limit: 25,
      search: debouncedStSearch,
    },
    {
      skip: !selectedCountry,
      refetchOnMountOrArgChange: true,
    }
  );

  useEffect(() => {
    if (!selectedCountry) return;

    setStState({
      search: '',
      page: 1,
      data: [],
      hasMore: true,
    });

    setValue('state', '');
  }, [selectedCountry, setValue]);

  // Process country data
  const countryOptions = useMemo(() => {
    return countryState.data.map((p: any) => ({
      label: p.name,
      value: p.id,
    }));
  }, [countryState.data]);

  const stOptions = useMemo(() => {
    return stState.data.map((p: any) => ({
      label: p.name,
      value: p.id,
    }));
  }, [stState.data]);

  useEffect(() => {
    if (!countryData?.results) return;

    setCountryState((prev) => {
      const merged =
        prev.page === 1
          ? [...countryData.results]
          : [...prev.data, ...countryData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!countryData.next,
      };
    });
  }, [countryData]);

  useEffect(() => {
    if (!stData?.results) return;

    setStState((prev) => {
      const merged =
        prev.page === 1
          ? [...stData.results]
          : [...prev.data, ...stData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!stData.next,
      };
    });
  }, [stData]);

  const handleCountrySearch = (value: string) => {
    setCountryState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleStSearch = (value: string) => {
    setStState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleCountryScrollEnd = () => {
    if (countryState.hasMore && !isCountryLoading && !isCountryFetching) {
      setCountryState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const handleStScrollEnd = () => {
    if (stState.hasMore && !isStLoading && !isStFetching) {
      setStState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };
  
  const [createSite, { isLoading }] = useCreateSiteMutation();

  const onSubmit = async (data: SiteFormData) => {
    try {
      await createSite({
        name: data.name,
        address_line1: data.address_line1,
        address_line2: data.address_line2,
        city: data.city,
        zip_code: data.zip_code,
        state: data.state || '',
        country: data.country || '',
      }).unwrap();

      toListing();
    } catch (error) {
      console.error('Failed to create site', error);
      const { fieldErrors } = parseApiError(error);
      const knownFields: (keyof SiteFormData)[] = [
        'name', 'address_line1', 'address_line2', 'city', 'zip_code', 'state', 'country',
      ];
      Object.entries(fieldErrors).forEach(([field, message]) => {
        if ((knownFields as string[]).includes(field)) {
          setError(field as keyof SiteFormData, { type: 'server', message });
        }
      });
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Create Site</h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className="formWrapper">
            <div className="formContainer">
              <form onSubmit={handleSubmit(onSubmit)}>
                <div className="fieldWrapper">
                  <div className="formField">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Site Name*
                    </Typography>
                    <Controller
                      name="name"
                      control={control}
                      rules={{ required: 'Site name is required' }}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          fullWidth
                          variant="outlined"
                          error={!!errors.name}
                          helperText={errors.name?.message}
                          placeholder="Enter site name"
                        />
                      )}
                    />
                  </div>
                  <div className="formField">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Address Line 1*
                    </Typography>
                    <Controller
                      name="address_line1"
                      control={control}
                      rules={{ required: 'Address Line 1 is required' }}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          fullWidth
                          variant="outlined"
                          error={!!errors.address_line1}
                          helperText={errors.address_line1?.message}
                          placeholder="Enter address line 1"
                        />
                      )}
                    />
                  </div>
                  <div className="formField">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Address Line 2
                    </Typography>
                    <Controller
                      name="address_line2"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          fullWidth
                          variant="outlined"
                          placeholder="Enter address line 2"
                        />
                      )}
                    />
                  </div>
                  <div className="formField">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      City*
                    </Typography>
                    <Controller
                      name="city"
                      control={control}
                      rules={{ required: 'City is required' }}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          fullWidth
                          variant="outlined"
                          error={!!errors.city}
                          helperText={errors.city?.message}
                          placeholder="Enter city"
                        />
                      )}
                    />
                  </div>
                  <div className="formField">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      ZIP/Postal Code *
                    </Typography>
                    <Controller
                      name="zip_code"
                      control={control}
                      rules={{ required: 'ZIP/Postal Code is required' }}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          fullWidth
                          variant="outlined"
                          error={!!errors.zip_code}
                          helperText={errors.zip_code?.message}
                          placeholder="Enter ZIP or postal code"
                        />
                      )}
                    />
                  </div>
                  <div className="formSplit">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Country*
                    </Typography>
                    <Controller
                      name="country"
                      control={control}
                      rules={{ required: 'Country is required' }}
                      render={({ field }) => (
                        <>
                          <AutoCompleteSelect
                            fullwidth
                            options={countryOptions}
                            value={field.value || ""}
                            loading={isCountryLoading || isCountryFetching}
                            placeholder="Select Country"
                            searchable
                            searchValue={countryState.search || ""}
                            onSearchChange={handleCountrySearch}
                            onChange={(val) => field.onChange(val)}
                            onScrollEnd={handleCountryScrollEnd}
                          />
                          {errors.country && (
                            <Typography
                              variant="caption"
                              color="error"
                              sx={{ mt: 0.5 }}
                            >
                              {errors.country.message}
                            </Typography>
                          )}
                        </>
                      )}
                    />
                  </div>
                  <div className="formSplit">
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      State*
                    </Typography>
                    <Controller
                      name="state"
                      control={control}
                      rules={{ required: 'State is required' }}
                      render={({ field }) => (
                        <>
                          <AutoCompleteSelect
                            fullwidth
                            options={stOptions}
                            value={field.value || ""}
                            loading={isStLoading || isStFetching}
                            placeholder="Select State"
                            searchable
                            searchValue={stState.search || ""}
                            onSearchChange={handleStSearch}
                            onChange={(val) => field.onChange(val)}
                            onScrollEnd={handleStScrollEnd}
                          />
                          {errors.state && (
                            <Typography
                              variant="caption"
                              color="error"
                              sx={{ mt: 0,
                                lineHeight: 1.2,
                                display: 'block',
                              }}
                            >
                              {errors.state.message}
                            </Typography>
                          )}
                        </>
                      )}
                    />
                  </div>
                </div>
                <Box
                  sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2 }}
                >
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={() => backToListing()}
                    className="button button__bordered--primary"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isLoading}
                    className="button button__solid--primary"
                  >
                    Create Site
                  </Button>
                </Box>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SiteCreate;
