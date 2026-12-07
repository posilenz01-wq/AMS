import {
  Autocomplete,
  Box,
  Button,
  CircularProgress,
  TextField,
  Typography,
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { useNavigate, useParams } from 'react-router-dom';

// Import API services
import { useGetCountriesQuery } from '../../store/api/countryApi';
import { useGetSiteByIdQuery, useUpdateSiteMutation } from '../../store/api/siteApi';
import { useGetStatesQuery } from '../../store/api/stateApi';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

// Types
import { Country } from '../../types/asset.types';
import { State } from '../../types/asset.types';

// Form Data Interface
interface SiteFormData {
  name: string;
  address_line1: string;
  address_line2?: string;
  city: string;
  zip_code: string;
  state: State | null;
  country: Country | null;
}

const SiteEdit: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { toListing, backToListing } = useAutoPaginationNavigation(navigate, '/sites');

  // Form setup
  const {
    control,
    handleSubmit,
    watch,
    setValue,
    reset,
    setError,
    formState: { errors }
  } = useForm<SiteFormData>({
    defaultValues: {
      name: '',
      // company: null,
      address_line1: '',
      address_line2: '',
      city: '',
      zip_code: '',
      state: null,
      country: null,
    }
  });

  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] = useState<boolean>(false);
  const [formInitialized, setFormInitialized] = useState(false);
  const [originalSite, setOriginalSite] = useState<SiteFormData | null>(null);

  // API Queries
  const { data: site, isLoading: isSiteLoading } = useGetSiteByIdQuery(id || '');

  const { data: countriesResponse, isLoading: isCountriesLoading } = useGetCountriesQuery({ dropdown: true });
  const countries = countriesResponse?.results || [];
  const [updateSite, { isLoading: isUpdating }] = useUpdateSiteMutation();

  // Watch country to fetch states
  const selectedCountry = watch('country');
  const { data: statesResponse } = useGetStatesQuery(
    { countryId: selectedCountry?.id || '', dropdown: true },
    { skip: !selectedCountry }
  );
  const states = statesResponse?.results || [];

  // Load site data
  useEffect(() => {
    if (!site || !countries.length) return;

    const country = countries.find((c) => c.id === site.country) || null;
    const state = states.find((s) => s.id === site.state) || null;

    const mapped: SiteFormData = {
      name: site.name,
      address_line1: site.address_line1,
      address_line2: site.address_line2,
      city: site.city,
      zip_code: site.zip_code,
      state,
      country,
    };

    if (!formInitialized || (formInitialized && !watch('state') && state)) {
      reset(mapped);
      setOriginalSite(mapped);
      setFormInitialized(true);
    }
  }, [site, countries, states, reset]);


  // Form submission handler
  const onSubmit = async (data: SiteFormData) => {
    if (!id) return;

    let hasChanges = false;

    if (originalSite) {
      hasChanges =
        data.name !== originalSite.name ||
        data.address_line1 !== originalSite.address_line1 ||
        data.address_line2 !== originalSite.address_line2 ||
        data.city !== originalSite.city ||
        data.zip_code !== originalSite.zip_code ||
        (data.country?.id || null) !== (originalSite.country?.id || null) ||
        (data.state?.id || null) !== (originalSite.state?.id || null);
    }

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }

    try {
      await updateSite({
        id,
        site: {
          name: data.name,
          address_line1: data.address_line1,
          address_line2: data.address_line2,
          city: data.city,
          zip_code: data.zip_code,
          state: data.state?.id || '',
          country: data.country?.id || '',
        },
        changeReason,
      }).unwrap();

      toListing();
    } catch (error) {
      console.error('Failed to update site', error);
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

  if (isSiteLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        Edit Site
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          <div className='formWrapper'>
            <div className='formContainer'>
              <form onSubmit={handleSubmit(onSubmit)}>
                <div className='fieldWrapper'>
                  <div className='formField'>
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

                  <div className='formField'>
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
                  <div className='formField'>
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
                          placeholder="Enter address line 2 (optional)"
                        />
                      )}
                    />
                  </div>
                  <div className='formField'>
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
                  <div className='formField'>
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
                          placeholder="Enter ZIP/Postal Code"
                        />
                      )}
                    />
                  </div>
                  <div className='formSplit'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Country*
                    </Typography>
                    <Controller
                      name="country"
                      control={control}
                      rules={{ required: 'Country is required' }}
                      render={({ field: { onChange, value } }) => (
                        <Autocomplete<Country>
                          options={countries || []}
                          getOptionLabel={(option) => option?.name || ''}
                          value={value}
                          loading={isCountriesLoading}
                          onChange={(_, newValue) => {
                            onChange(newValue);
                            setValue('state', null); // Reset state when country changes
                          }}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              variant="outlined"
                              error={!!errors.country}
                              helperText={errors.country?.message}
                            />
                          )}
                          placeholder="Select country"
                        />
                      )}
                    />
                  </div>
                  <div className='formSplit'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      State
                    </Typography>
                    <Controller
                      name="state"
                      control={control}
                      render={({ field: { onChange, value } }) => (
                        <Autocomplete
                          options={states}
                          getOptionLabel={(option) => option?.name || ''}
                          value={value}
                          onChange={(_, newValue) => onChange(newValue)}
                          disabled={!selectedCountry}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              variant="outlined"
                              error={!!errors.state}
                              helperText={errors.state?.message || (
                                !selectedCountry ? 'Select a country first' : ''
                              )}
                            />
                          )}
                          placeholder="Select state"
                        />
                      )}
                    />
                  </div>

                  {id && showChangeReasonPrompt && (
                    <div className="formField">
                      <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                        Reason for Change *
                      </Typography>
                      <TextField
                        fullWidth
                        required
                        name="changeReason"
                        value={changeReason}
                        onChange={(e) => setChangeReason(e.target.value)}
                        error={!changeReason}
                        helperText={
                          !changeReason ? 'Please provide a reason' : ''
                        }
                        placeholder="Enter reason for change"
                      />
                    </div>
                  )}
                </div>
                <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 3 }}>
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={() => backToListing()}
                    className='button button__bordered--primary'
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isUpdating}
                    className='button button__solid--primary'
                  >
                    Update Site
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

export default SiteEdit;
