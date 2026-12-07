
import { useState, useEffect, useMemo } from 'react';
import { useForm, Controller } from "react-hook-form";
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Grid,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormControlLabel,
  Checkbox,
  Box,
  Button,
  CircularProgress,
  FormHelperText,
} from "@mui/material";
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import Autocomplete from "@mui/material/Autocomplete";
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import { useGetUsersDropdownQuery } from '@/store/api/userApi';
import { useGetSitesDropdownQuery } from '@/store/api/siteApi';
import { useToast } from '../common/Toast/ToastProvider';
import { useDebounce } from '../../hooks/useDebounce';

// IMPORT your RTK query hook
import { useCreateLocationMutation, useGetLocationsQuery, useGetLocationTypesQuery } from '../../store/api/locationApi';

interface Site { id: string; name: string; }

/* ===============================
   CONSTANTS
================================ */


const PARENT_LOCATION_TYPE_MAP: Record<string, string | null> = {
  BUILDING: null,
  BLOCK: 'BUILDING',
  FLOOR: 'BLOCK',
  ZONE: 'FLOOR',
  ROOM: 'ZONE',
  SUB_LOCATION: 'ROOM',
};

/* ===============================
   TYPES
================================ */

interface LocationType {
  id: string;
  name: string;
  parent_location?: string | null;
  site?: { id: string } | string;
}

/* ===============================
   TYPES
   ===============================*/

// Form Data Interface
interface LocationFormData {
  name: string;
  site: Site | null;
  location_type: string;
  description?: string;
  parentLocation?: LocationType | null;
  coordinates: {
    latitude?: number | string | null;
    longitude?: number | string | null;
  };
  contact_person?: string;
}

interface AddLocationFormProps {
  openAddLocation: boolean;
  setOpenAddLocation: (v: boolean) => void;
  refetchLocations?: () => Promise<any>;
}

const AddLocationForm = ({
  openAddLocation,
  setOpenAddLocation,
  refetchLocations,
}: AddLocationFormProps) => {

    const [locationSearch, setLocationSearch] = useState("");
    const [debouncedLocationSearch, setDebouncedLocationSearch] = useState("");

    const [createLocation, { isLoading: isCreating }] =
        useCreateLocationMutation();

    const {
        control,
        handleSubmit,
        watch,
        reset,
        getValues,
        setValue,
        formState: { errors },
    } = useForm<LocationFormData>({
        defaultValues: {
        name: "",
        site: null,
        location_type: "",
        description: "",
        parentLocation: null,
        coordinates: { latitude: "", longitude: "" },
        contact_person: "",
        },
    });

    // Watch selected site
    const selectedSite = watch("site");

    const selectedLocationType = watch("location_type");

    const parentLocationType = selectedLocationType
    ? PARENT_LOCATION_TYPE_MAP[selectedLocationType]
    : null;

    const shouldShowParentDropdown = selectedLocationType !== 'BUILDING';

    const { showToast } = useToast();

    const { data: locationTypes } = useGetLocationTypesQuery({dropdown: true});

    // Dropdown state management for infinite-scroll pagination
    const [userState, setUserState] = useState({
        search: '',
        page: 1,
        data: [] as { id: string; name: string }[],
        hasMore: true,
    });
    const [siteState, setSiteState] = useState({
        search: '',
        page: 1,
        data: [] as Site[],
        hasMore: true,
    });

    const debouncedUserSearch = useDebounce(userState.search, 300);
    const debouncedSiteSearch = useDebounce(siteState.search, 300);

    const {
        data: userData,
        isLoading,
        isFetching,
        isError: isUsersError,
        error: usersError,
    } = useGetUsersDropdownQuery({
        dropdown: true,
        page: userState.page,
        limit: 25,
        search: debouncedUserSearch || undefined,
    });

    useEffect(() => {
        if (!userData?.results) return;

        setUserState((prev) => ({
            ...prev,
            data: prev.page === 1 ? userData.results : [...prev.data, ...userData.results],
            hasMore: !!userData.next,
        }));
    }, [userData]);

    const handleUserSearch = (searchValue: string) => {
        setUserState({ search: searchValue, page: 1, data: [], hasMore: true });
    };

    const handleUserScrollEnd = () => {
        if (userState.hasMore && !isLoading && !isFetching) {
            setUserState((prev) => ({ ...prev, page: prev.page + 1 }));
        }
    };

    const userOptions = useMemo(
        () => userState.data.map((u) => ({ label: u.name, value: u.id })),
        [userState.data]
    );

    const { data: sitesResponse, isLoading: isSitesLoading, isFetching: isSitesFetching } = useGetSitesDropdownQuery({
        dropdown: true,
        page: siteState.page,
        limit: 25,
        search: debouncedSiteSearch || undefined,
    });

    useEffect(() => {
        if (!sitesResponse) return;

        const newSites = Array.isArray(sitesResponse)
            ? sitesResponse
            : (sitesResponse as PaginatedResponse<Site>).results || [];

        setSiteState((prev) => ({
            ...prev,
            data: prev.page === 1 ? newSites : [...prev.data, ...newSites],
            hasMore: !Array.isArray(sitesResponse) ? !!(sitesResponse as PaginatedResponse<Site>).next : false,
        }));
    }, [sitesResponse]);

    const handleSiteSearch = (searchValue: string) => {
        setSiteState({ search: searchValue, page: 1, data: [], hasMore: true });
    };

    const handleSiteScrollEnd = () => {
        if (siteState.hasMore && !isSitesLoading && !isSitesFetching) {
            setSiteState((prev) => ({ ...prev, page: prev.page + 1 }));
        }
    };

    useEffect(() => {
        const timer = setTimeout(() => {
            setDebouncedLocationSearch(locationSearch);
        }, 400); // 400ms debounce

        return () => clearTimeout(timer);
    }, [locationSearch]);
    
    // API Queries
    interface PaginatedResponse<T> {
        results: T[];
        count: number;
        next: string | null;
        previous: string | null;
    }

    const sites = siteState.data;

    const siteOptions = useMemo(
        () => sites.map((s) => ({ label: s.name, value: s.id })),
        [sites]
    );

    const { data: locationsResponse, isLoading: isLocationsLoading } =
    useGetLocationsQuery(
        {
        siteId: selectedSite?.id || "",
        locationType: parentLocationType || undefined,
        activeOnly: true,
        dropdown: true,
        pageSize: 50,
        search: debouncedLocationSearch,   // ✅ use debounced value
        },
        {
        skip: !selectedSite || selectedLocationType === "BUILDING",
        }
    );  

    type LocationFromQuery =
      NonNullable<typeof locationsResponse> extends (infer T)[]
        ? T
        : NonNullable<typeof locationsResponse> extends { results: (infer T)[] }
          ? T
          : never;
    
    const allLocations: LocationFromQuery[] =
        Array.isArray(locationsResponse)
          ? (locationsResponse ?? [])
          : (locationsResponse?.results ?? []);
    
    const parentLocations = allLocations
      .filter(loc => {
        // Exclude self
        //if (locationId && loc.id === locationId) return false;
    
        const locSiteId =
          typeof loc.site === 'string' ? loc.site : loc.site?.id;
    
        // Ensure same site
        if (selectedSite && locSiteId !== selectedSite.id) return false;
    
        return true;
      })
      .sort((a, b) => a.name.localeCompare(b.name));

    // Transform locations to tree structure
    const locationTree = useMemo(() => {
    if (!parentLocations.length) return [];
    return transformToTreeStructure(
        parentLocations.map(loc => ({
        id: loc.id,
        name: loc.name,
        parent_location: loc.parent_location || null,
        }))
    );
    }, [parentLocations]);


    const handleLocationSubmit = async (formData: LocationFormData) => {
        try {
            const locationData = {
            name: formData.name,
            site: formData.site?.id ?? "",
            location_type: formData.location_type ?? "",
            description: formData.description ?? "",
            parent_location: formData.parentLocation?.id ?? null,
            latitude: formData.coordinates.latitude ?? null,
            longitude: formData.coordinates.longitude ?? null,
            contact_person: formData.contact_person ?? "",
            };

            await createLocation(locationData).unwrap();

            showToast('Location created successfully', 'success');

            if (refetchLocations) await refetchLocations();

            setOpenAddLocation(false);
            reset();
        } catch (error) {
            showToast('Failed to create location', 'error');
        }
    };

  return (
    <Dialog
      open={openAddLocation}
      onClose={() => setOpenAddLocation(false)}
      fullWidth
      maxWidth="md"
    >
      <DialogTitle>Add Location</DialogTitle>
      <DialogContent
            dividers
            sx={{
              padding: 1,
              overflow: 'visible',   // ⬅️ remove internal scroll
            }}
        >
        <div className="appWrapper" style={{ padding: 0, margin: 0 }}>
            <div className="appGridContainer">
                <div className="gridWrapper">
                <div className="formWrapper">
                    <div className="formContainer">
                    <form onSubmit={handleSubmit(handleLocationSubmit)}>
                        <h3 className="formTitle" style={{ marginBottom: 16, marginTop: 8 }}>Location Information</h3>

                        <Grid container spacing={5}>
                        {/* Location Name */}
                        <Grid size={{ xs: 12, sm: 6, md: 4 }} sx={{ width: "30%" }}>
                            <Controller
                            name="name"
                            control={control}
                            rules={{ required: "Location name is required" }}
                            render={({ field }) => (
                                <TextField
                                {...field}
                                label="Location Name"
                                fullWidth
                                error={!!errors.name}
                                helperText={errors.name?.message}
                                />
                            )}
                            />
                        </Grid>

                        {/* Site Select */}
                        <Grid size={{ xs: 12, sm: 6, md: 4 }} sx={{ width: "30%" }}>
                            <Controller
                                name="site"
                                control={control}
                                rules={{ required: 'Site is required' }}
                                render={({ field: { onChange, value, name: fieldName } }) => (
                                    <FormControl fullWidth error={!!errors.site}>
                                    <AutoCompleteSelect
                                        fullwidth
                                        options={siteOptions}
                                        value={value?.id || ''}
                                        onChange={(val) => {
                                        const selected = sites.find((s) => s.id === val);
                                        onChange(selected || null);
                                        setValue('parentLocation', null);
                                        }}
                                        label="Site"
                                        placeholder="Select Site"
                                        loading={isSitesLoading || isSitesFetching}
                                        searchable
                                        searchValue={siteState.search}
                                        onSearchChange={handleSiteSearch}
                                        onScrollEnd={handleSiteScrollEnd}
                                    />
                                    {errors.site && <FormHelperText>{errors.site.message}</FormHelperText>}
                                    </FormControl>
                                )}
                                />
                        </Grid>

                        {/* Location Type */}
                        <Grid size={{ xs: 12, sm: 6, md: 4 }} sx={{ width: "30%" }}>
                            <Controller
                            name="location_type"
                            control={control}
                            rules={{ required: "Location type is required" }}
                            render={({ field: { onChange, value } }) => (
                                <Autocomplete
                                    options={locationTypes || []}
                                    getOptionLabel={(opt) => opt?.label || ""}
                                    value={locationTypes?.find((o) => o.value === value) ?? null}
                                    onChange={(_, newValue) => {
                                        onChange(newValue?.value || "");
                                        reset({ ...getValues(), parentLocation: null });
                                    }}
                                    isOptionEqualToValue={(opt, val) => opt.value === val.value}
                                    renderInput={(params) => (
                                        <TextField
                                        {...params}
                                        label="Location Type"
                                        error={!!errors.location_type}
                                        helperText={errors.location_type?.message}
                                        />
                                    )}
                                    />

                            )}
                            />
                        </Grid>

                        {/* Parent Location */ }
                        <div className='formSplit'>
                            {/* Parent Location */}  
                            {/* BUILDING → SITE AS PARENT */}
                            {selectedLocationType === 'BUILDING' && (
                                <FormControl fullWidth disabled>
                                <InputLabel>Parent Location</InputLabel>
                                <Select value={selectedSite?.id || ''} label="Parent Site">
                                    {sites.map((site) => (
                                    <MenuItem key={site.id} value={site.id}>
                                        {site.name}
                                    </MenuItem>
                                    ))}
                                </Select>
                                <FormHelperText>
                                    Parent is derived from selected Site
                                </FormHelperText>
                                </FormControl>
                            )}
    
                            {/* NON-BUILDING → LOCATION TREE */}
                            {shouldShowParentDropdown  && (
                                <Controller
                                name="parentLocation"
                                control={control}
                                render={({ field }) =>
                                    isLocationsLoading ? (
                                    <CircularProgress size={20} />
                                    ) : (
                                    <TreeSelect
                                        items={locationTree}
                                        value={field.value?.id || ""}
                                        onChange={(id) => {
                                            const loc = parentLocations.find((l) => l.id === id);
                                            field.onChange(loc || null);
                                        }}
                                        label="Parent Location"
                                        placeholder="Select Location"
                                        onSearchChange={(val) => setLocationSearch(val)}   // ✅ add this
                                    />
                                    )
                                }
                                />
                            )}
                        </div>
    

                        {/* Description */}
                        <Grid size={{ xs: 12, sm: 6, md: 4 }} sx={{ width: "30%" }}>
                            <Controller
                            name="description"
                            control={control}
                            render={({ field }) => (
                                <TextField
                                {...field}
                                label="Description"
                                fullWidth
                                multiline
                                rows={3}
                                />
                            )}
                            />
                        </Grid>
                        </Grid>

                        {/* Address Details Section */}
                        <div className="fieldGroup" style={{ marginBottom: '2rem', marginTop: '2rem' }}>
                        <h3 className="formTitle">Address Details</h3>
                        <Grid container spacing={3}>
                            {/* Latitude */}
                            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Controller
                                name="coordinates.latitude"
                                control={control}
                                render={({ field }) => (
                                <TextField
                                    {...field}
                                    label="Latitude"
                                    fullWidth
                                    type="number"
                                />
                                )}
                            />
                            </Grid>

                            {/* Longitude */}
                            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Controller
                                name="coordinates.longitude"
                                control={control}
                                render={({ field }) => (
                                <TextField
                                    {...field}
                                    label="Longitude"
                                    fullWidth
                                    type="number"
                                />
                                )}
                            />
                            </Grid>
                        </Grid>
                        </div>

                        {/* Contact Information Section */}
                        <div className="fieldGroup" style={{ marginBottom: '2rem' }}>
                        <h3 className="formTitle">Contact Information</h3>
                        <Grid container spacing={3} >
                            {/* Contact Person */}
                            <Grid size={{ xs: 12, sm: 6, md: 4 }} sx={{ minWidth: 200 }}>
                            <Controller
                                name="contact_person"
                                control={control}
                                render={({ field: { onChange, value } }) => (
                                    <FormControl fullWidth error={isUsersError}>
                                    <AutoCompleteSelect
                                        fullwidth
                                        options={userOptions}
                                        value={value ?? ''}
                                        onChange={(val) => onChange(val === '' || val == null ? null : val)}
                                        label="Contact Person"
                                        placeholder="Select Contact Person"
                                        loading={isLoading || isFetching}
                                        searchable
                                        searchValue={userState.search}
                                        onSearchChange={handleUserSearch}
                                        onScrollEnd={handleUserScrollEnd}
                                    />
                                    {isUsersError && (
                                        <FormHelperText>
                                        {usersError && 'message' in usersError
                                            ? String(usersError.message)
                                            : 'Failed to load users. Contact Person options unavailable.'}
                                        </FormHelperText>
                                    )}
                                    </FormControl>
                                )}
                                />
                            </Grid>

                        </Grid>
                        </div>

                        {/* Action Buttons */}
                        <Box sx={{ mt: 2, display: "flex", justifyContent: "flex-end", gap: 2 }}>
                        <Button variant="outlined" onClick={() => setOpenAddLocation(false)}>
                            Cancel
                        </Button>
                        <Button
                            type="submit"
                            variant="contained"
                            startIcon={isCreating ? <CircularProgress size={20} /> : null}
                        >
                            Create Location
                        </Button>
                        </Box>
                    </form>
                    </div>
                </div>
                </div>
            </div>
        </div>

        
      </DialogContent>
    </Dialog>
  );
};

export default AddLocationForm;