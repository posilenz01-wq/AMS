import React, {
  useRef,
  useState,
  useEffect,
  useCallback,
  useMemo,
} from 'react';
import { Button, CircularProgress, Typography } from '@mui/material';
import styles from './AssetCreate.module.scss';
import AssetDetail from './AddAssetSteps/AssetDetails';
import PurchaseDetail from './AddAssetSteps/PurchaseDetails';
import Location from './AddAssetSteps/Location';
import WarrantyDetails from './AddAssetSteps/WarrantyDetails';
import FinancialInformation from './AddAssetSteps/FinancialInformation';
import { useToast } from '../../../components/common/Toast/ToastProvider';
import FormSchemaRenderer from '../../../components/customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '../../../types/customForms.types';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '../../../store/api/customFormsApi';

import { useAppDispatch } from '@/hooks/useAppDispatch';
import { useAppSelector } from '@/hooks/useAppSelector';
import {
  resetAssetForm,
  AssetFormState,
  setAssetForm,
  Warranties,
  setFormResetTrigger,
} from '@/store/slices/assetCreateSlice';
import {
  useCreateAssetMutation,
  useUpdateAssetMutation,
  useGetAssetCategoriesDropdownQuery,
  useGetAssetConditionsDropdownQuery,
  useGetAssetsDropdownQuery,
  useGetAssetStatusDropdownQuery,
} from '@/store/api/assetApi';
import {
  useGetCurrentUserQuery,
  useGetUsersDropdownQuery,
} from '@/store/api/userApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useGetDepreciationStatusQuery } from '@/store/api/depreciationApi';
import { useGetManufacturerDataDropdownQuery } from '@/store/api/manufacturerApi';
import { useGetModelDataDropdownQuery } from '@/store/api/modelApi';
import assetService from '@/services/assetService';
import { transformToTreeStructure } from '@/utils/treeUtils';
import { AssetCategory } from '@/types/asset.types';
import { parseApiError } from '@/utils/apiFieldErrors';

import {
  warrantyDetailSchema,
  purchaseDetailsSchema,
  assetDetailsSchema,
  locationSchema,
  otherInformationSchema,
  integrationSchema,
  documentSchema,
  financialInformationSchema,
} from './validationSchemas';

import { useNavigate } from 'react-router-dom';
import { useUpdateWorkflowTransactionMutation } from '@/store/api/workflowTransactionApi';
import { validateAllSchemas } from '@/utils/validationHelpers';
import { UserDropDown } from '@/types/user.types';
import { useDebounce } from '@/hooks/useDebounce';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const DEBOUNCE_MS = 400;
type AssetCreateProps = {
  assetData?: any;
  edit?: boolean;
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  workflowTransaction?: string;
  setIsEditWorkflow?: React.Dispatch<React.SetStateAction<boolean>>;
  approvalTaskRefetch?: () => void;
};

const AssetCreate: React.FC<AssetCreateProps> = ({
  assetData,
  edit = false,
  isWorkflowEdit = false,
  modifiable,
  workflowTransaction,
  setIsEditWorkflow,
  approvalTaskRefetch,
}) => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const formState = useAppSelector(
    (s: { assetCreate: AssetFormState }) => s.assetCreate
  );

  const { backToListing, toListing } = useCompletePaginationNavigation(
    navigate,
    '/assets'
  );

  const [createAsset, { isLoading }] = useCreateAssetMutation();
  const [updateAsset, { isLoading: updateLoading }] = useUpdateAssetMutation();
  const [updateTransaction] = useUpdateWorkflowTransactionMutation();
  const { showToast } = useToast();

  const [showAllErrors, setShowAllErrors] = useState(false);
  const [userSearch, setUserSearch] = useState('');
  const [userPage, setUserPage] = useState(1);
  const [allUsers, setAllUsers] = useState<UserDropDown[]>([]);
  const [hasMoreUsers, setHasMoreUsers] = useState(true);

  // Custom form state
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});

  // API (server-side) validation errors, keyed by backend field path
  // (e.g. "asset_tag", "warranties[0].warranty_from"), mapped back onto
  // the field that caused them after a failed submit.
  const [apiFieldErrors, setApiFieldErrors] = useState<Record<string, string>>({});
  const { nonArrayApiErrors, warrantyApiErrors } = useMemo(() => {
    const nonArray: Record<string, string> = {};
    const warranty: Record<number, Record<string, string>> = {};
    Object.entries(apiFieldErrors).forEach(([path, msg]) => {
      const match = path.match(/^warranties\[(\d+)\]\.(.+)$/);
      if (match) {
        const index = Number(match[1]);
        warranty[index] = { ...(warranty[index] || {}), [match[2]]: msg };
      } else {
        nonArray[path] = msg;
      }
    });
    return { nonArrayApiErrors: nonArray, warrantyApiErrors: warranty };
  }, [apiFieldErrors]);
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<Record<string, { is_hidden: boolean; is_mandatory: boolean }>>({});
  const [isSystemFieldsLoaded, setIsSystemFieldsLoaded] = useState(false);

  const debouncedUserSearch = useDebounce(userSearch, DEBOUNCE_MS);

  // Get entity content types for dynamic content type ID
  const { data: entityContentTypes, isLoading: isLoadingContentTypes, error: contentTypesError } = useGetEntityContentTypesQuery();
  const assetContentTypeId = entityContentTypes?.find(
    (entity) => entity.value === 'asset'
  )?.content_type_id;

  // Get form schema to determine when system fields are ready
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(assetContentTypeId!, {
    skip: !assetContentTypeId,
    refetchOnMountOrArgChange: true,
  });

  // Handle content types loading error
  React.useEffect(() => {
    if (contentTypesError) {
      showToast('Failed to load content types for custom forms', 'error');
    }
    if (formSchemaError) {
      showToast('Failed to load form schema', 'error');
    }
  }, [contentTypesError, formSchemaError, showToast]);

  // Initialize system fields config when form schema loads
  React.useEffect(() => {
    if (formSchema?.system_sections) {
      const systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }> = {};
      
      formSchema.system_sections.forEach(section => {
        section.fields.forEach(field => {
          systemFieldsConfig[field.slug] = {
            is_hidden: field.is_hidden,
            is_mandatory: field.is_mandatory,
          };
        });
      });
      
      setSystemFieldsConfig(systemFieldsConfig);
      setIsSystemFieldsLoaded(true);
    } else if (formSchema && !formSchema.system_sections) {
      // If schema loaded but no system sections, still mark as loaded
      setIsSystemFieldsLoaded(true);
    }
  }, [formSchema]);

  // Handle system fields loaded callback from FormSchemaRenderer (for consistency)
  const handleSystemFieldsLoaded = React.useCallback((config: Record<string, { is_hidden: boolean; is_mandatory: boolean }>) => {
    setSystemFieldsConfig(config);
    setIsSystemFieldsLoaded(true);
  }, []);

  const { data: currentUserData } = useGetCurrentUserQuery();
  const {
    data: allUsersData,
    isLoading: isLoadingUsers,
    isFetching: isFetchingUsers,
    isError: isUsersError,
  } = useGetUsersDropdownQuery({
    name: debouncedUserSearch,
    page: userPage,
    limit: 20,
  });

  useEffect(() => {
    if (allUsersData?.results) {
      const newUsers = allUsersData.results.map((user) => ({
        id: user?.id,
        name: user?.name,
        email: user?.email,
      }));
      if (userPage === 1) setAllUsers(newUsers);
      else setAllUsers((prev) => [...prev, ...newUsers]);
      setHasMoreUsers(newUsers.length === 20);
    }
  }, [allUsersData, userPage]);

  useEffect(() => {
    setUserPage(1);
  }, [userSearch]);

  const isUsersLoading = isLoadingUsers || isFetchingUsers;
  const company_ID = currentUserData?.data?.company_details?.id || '';

  // --- Asset Details dropdowns (categories, statuses, conditions, assets, locations) ---
  const [categorySearch, setCategorySearch] = useState('');
  const [locationSearch, setLocationSearch] = useState('');

  const [statusSearch, setStatusSearch] = useState('');
  const [statusPage, setStatusPage] = useState(1);
  const [allStatuses, setAllStatuses] = useState<any[]>([]);
  const [hasMoreStatuses, setHasMoreStatuses] = useState(true);

  const [conditionSearch, setConditionSearch] = useState('');
  const [conditionPage, setConditionPage] = useState(1);
  const [allConditions, setAllConditions] = useState<any[]>([]);
  const [hasMoreConditions, setHasMoreConditions] = useState(true);

  const [assetSearch, setAssetSearch] = useState('');
  const [assetPage, setAssetPage] = useState(1);
  const [allAssets, setAllAssets] = useState<any[]>([]);
  const [hasMoreAssets, setHasMoreAssets] = useState(true);

  const debouncedCategorySearch = useDebounce(categorySearch, DEBOUNCE_MS);
  const debouncedLocationSearch = useDebounce(locationSearch, DEBOUNCE_MS);
  const debouncedStatusSearch = useDebounce(statusSearch, DEBOUNCE_MS);
  const debouncedConditionSearch = useDebounce(conditionSearch, DEBOUNCE_MS);
  const debouncedAssetSearch = useDebounce(assetSearch, DEBOUNCE_MS);

  useEffect(() => {
    setStatusPage(1);
  }, [debouncedStatusSearch]);
  useEffect(() => {
    setConditionPage(1);
  }, [debouncedConditionSearch]);
  useEffect(() => {
    setAssetPage(1);
  }, [debouncedAssetSearch]);

  const {
    data: categoriesData,
    isLoading: isCategoriesLoading,
    isFetching: isCategoriesFetching,
    isError: isCategoriesError,
    refetch: refetchCategories,
  } = useGetAssetCategoriesDropdownQuery({
    search: debouncedCategorySearch,
  });
  const {
    data: assetConditionsData,
    isLoading: isAssetConditionsLoading,
    isFetching: isAssetConditionsFetching,
    isError: isAssetConditionsError,
  } = useGetAssetConditionsDropdownQuery({
    dropdown: true,
    search: debouncedConditionSearch,
    page: conditionPage,
    limit: 25,
  });
  const {
    data: assetStatusesData,
    isLoading: isAssetStatusLoading,
    isFetching: isAssetStatusFetching,
    isError: isAssetStatusError,
  } = useGetAssetStatusDropdownQuery({
    dropdown: true,
    search: debouncedStatusSearch,
    page: statusPage,
    limit: 25,
  });
  const {
    data: assetsData,
    isError: assetError,
    isLoading: assetLoading,
    isFetching: assetFetching,
  } = useGetAssetsDropdownQuery({
    page: assetPage,
    limit: 25,
    dropdown: true,
    search: debouncedAssetSearch,
  });
  const {
    data: locationsData,
    isLoading: isLocationsLoading,
    isFetching: isLocationsFetching,
    isError: isLocationsError,
    refetch: refetchLocations,
  } = useGetLocationsDropdownQuery({
    search: debouncedLocationSearch,
  });

  useEffect(() => {
    if (assetStatusesData?.results) {
      if (statusPage === 1) {
        setAllStatuses(assetStatusesData.results);
      } else {
        setAllStatuses((prev) => [...prev, ...assetStatusesData.results]);
      }
      setHasMoreStatuses(!!assetStatusesData.next);
    }
  }, [assetStatusesData, statusPage]);
  useEffect(() => {
    if (assetConditionsData?.results) {
      if (conditionPage === 1) {
        setAllConditions(assetConditionsData.results);
      } else {
        setAllConditions((prev) => [...prev, ...assetConditionsData.results]);
      }
      setHasMoreConditions(!!assetConditionsData.next);
    }
  }, [assetConditionsData, conditionPage]);
  useEffect(() => {
    if (assetsData?.results) {
      if (assetPage === 1) {
        setAllAssets(assetsData.results);
      } else {
        setAllAssets((prev) => [...prev, ...assetsData.results]);
      }
      setHasMoreAssets(!!assetsData.next);
    }
  }, [assetsData, assetPage]);

  const categoryTree = useMemo(() => {
    if (!categoriesData?.results?.length) return [];
    const withParent = (categoriesData.results as AssetCategory[]).map((cat) => ({
      id: cat.id,
      name: cat.name,
      parent_category: cat.parent_category ?? null,
    }));
    return transformToTreeStructure(withParent);
  }, [categoriesData?.results]);

  const locationTree = useMemo(() => {
    if (!locationsData?.results?.length) return [];
    const withParent = locationsData.results.map((loc: any) => ({
      id: loc.id,
      name: loc.name,
      parent_location: loc.parent_location ?? null,
      site_name: loc.site_name ?? '',
    }));
    return transformToTreeStructure(withParent);
  }, [locationsData?.results]);

  const assetStatusOptions = useMemo(
    () =>
      allStatuses.map((item: any) => ({ label: item.name, value: item.id })),
    [allStatuses]
  );
  const assetConditionsOptions = useMemo(
    () =>
      allConditions.map((item: any) => ({ label: item.name, value: item.id })),
    [allConditions]
  );
  const parentAssetOptions = useMemo(
    () =>
      allAssets.map((asset: any) => ({
        label: `${asset.asset_name} - ${asset.asset_tag}`,
        value: asset.id,
      })),
    [allAssets]
  );

  // --- Purchase dropdowns (manufacturers, models, suppliers) ---
  const [manufacturerData, setManufacturerData] = useState<
    { label: string; value: string }[]
  >([]);
  const [manufacturerSearch, setManufacturerSearch] = useState('');
  const [manufacturerPage, setManufacturerPage] = useState(1);
  const [hasMoreManufacturers, setHasMoreManufacturers] = useState(true);
  const [isLoadingManufacturers, setIsLoadingManufacturers] = useState(false);
  const [manufacturersError, setManufacturersError] = useState(false);

  const [modelList, setModelList] = useState<
    { label: string; value: string }[]
  >([]);
  const [modelSearch, setModelSearch] = useState('');
  const [modelPage, setModelPage] = useState(1);
  const [hasMoreModels, setHasMoreModels] = useState(true);
  const [isLoadingModels, setIsLoadingModels] = useState(false);
  const [modelsError, setModelsError] = useState(false);

  const [supplierData, setSupplierData] = useState<
    { label: string; value: string }[]
  >([]);
  const [supplierSearch, setSupplierSearch] = useState('');
  const [supplierPage, setSupplierPage] = useState(1);
  const [hasMoreSuppliers, setHasMoreSuppliers] = useState(true);
  const [isLoadingSuppliers, setIsLoadingSuppliers] = useState(false);
  const [suppliersError, setSuppliersError] = useState(false);

  const { refetch: refetchManufacturers } = useGetManufacturerDataDropdownQuery({
    dropdown: true
  });
  const { refetch: refetchModels } = useGetModelDataDropdownQuery({
    dropdown: true,
  });

  const debouncedManufacturerSearch = useDebounce(
    manufacturerSearch,
    DEBOUNCE_MS
  );
  const debouncedModelSearch = useDebounce(modelSearch, DEBOUNCE_MS);
  const debouncedSupplierSearch = useDebounce(supplierSearch, DEBOUNCE_MS);

  useEffect(() => {
    setManufacturerPage(1);
  }, [debouncedManufacturerSearch]);
  useEffect(() => {
    setModelPage(1);
  }, [debouncedModelSearch]);
  useEffect(() => {
    setSupplierPage(1);
  }, [debouncedSupplierSearch]);

  const manufacturerInFlightRef = useRef<string | null>(null);
  const loadManufacturers = useCallback(async (search = '', page = 1) => {
    const key = `mfr-${search}-${page}`;
    if (manufacturerInFlightRef.current === key) return;
    manufacturerInFlightRef.current = key;
    try {
      setIsLoadingManufacturers(true);
      setManufacturersError(false);
      const response = await assetService.getManufacturersDropdown(
        search,
        undefined,
        undefined,
        page,
        20
      );
      const newData = response.map((item: any) => ({
        label: item.name,
        value: item.id,
      }));
      if (page === 1) setManufacturerData(newData);
      else setManufacturerData((prev) => [...prev, ...newData]);
      setHasMoreManufacturers(newData.length === 20);
    } catch (e) {
      setManufacturersError(true);
    } finally {
      setIsLoadingManufacturers(false);
      manufacturerInFlightRef.current = null;
    }
  }, []);

  const modelInFlightRef = useRef<string | null>(null);
  const loadModels = useCallback(
    async (search = '', page = 1, manufacturerId?: string) => {
      const mfr = manufacturerId || undefined;
      const key = `mod-${search}-${page}-${mfr ?? ''}`;
      if (modelInFlightRef.current === key) return;
      modelInFlightRef.current = key;
      try {
        setIsLoadingModels(true);
        setModelsError(false);
        const response = await assetService.getModelsDropdown(
          search,
          mfr,
          undefined,
          undefined,
          page,
          20
        );
        const newData = response.map((item: any) => ({
          label: item.name,
          value: item.id,
        }));
        if (page === 1) setModelList(newData);
        else setModelList((prev) => [...prev, ...newData]);
        setHasMoreModels(newData.length === 20);
      } catch (e) {
        setModelsError(true);
      } finally {
        setIsLoadingModels(false);
        modelInFlightRef.current = null;
      }
    },
    []
  );

  const supplierInFlightRef = useRef<string | null>(null);
  const loadSuppliers = useCallback(async (search = '', page = 1) => {
    try {
      setIsLoadingSuppliers(true);
      setSuppliersError(false);

      const response = await assetService.getSuppliersDropdown({
        search: search,
        page: page,
        limit: 100,
      });
      const newData =
        response?.results?.map((item: any) => ({
          label: item.name,
          value: item.id,
        })) ?? [];
      if (page === 1) setSupplierData(newData);
      else setSupplierData((prev) => [...prev, ...newData]);
      setHasMoreSuppliers(newData.length === 20);
    } catch (e) {
      setSuppliersError(true);
    } finally {
      setIsLoadingSuppliers(false);
      supplierInFlightRef.current = null;
    }
  }, []);

  const lastManufacturerRequestRef = useRef<{
    search: string;
    page: number;
  } | null>(null);
  useEffect(() => {
    const same =
      lastManufacturerRequestRef.current?.search ===
        debouncedManufacturerSearch &&
      lastManufacturerRequestRef.current?.page === manufacturerPage;
    if (same) return;
    lastManufacturerRequestRef.current = {
      search: debouncedManufacturerSearch,
      page: manufacturerPage,
    };
    loadManufacturers(debouncedManufacturerSearch, manufacturerPage);
  }, [debouncedManufacturerSearch, manufacturerPage, loadManufacturers]);

  const lastModelRequestRef = useRef<{
    search: string;
    page: number;
    manufacturer: string | undefined;
  } | null>(null);
  useEffect(() => {
    const same =
      lastModelRequestRef.current?.search === debouncedModelSearch &&
      lastModelRequestRef.current?.page === modelPage &&
      lastModelRequestRef.current?.manufacturer === formState.manufacturer;
    if (same) return;
    lastModelRequestRef.current = {
      search: debouncedModelSearch,
      page: modelPage,
      manufacturer: formState.manufacturer,
    };
    loadModels(debouncedModelSearch, modelPage, formState.manufacturer);
  }, [debouncedModelSearch, modelPage, loadModels, formState.manufacturer]);

  const prevManufacturerRef = useRef<string | undefined>(formState.manufacturer);
  useEffect(() => {
    if (prevManufacturerRef.current !== formState.manufacturer) {
      prevManufacturerRef.current = formState.manufacturer;
      setModelList([]);
      setModelPage(1);
      setHasMoreModels(true);
    }
  }, [formState.manufacturer]);

  const lastSupplierRequestRef = useRef<{
    search: string;
    page: number;
  } | null>(null);
  useEffect(() => {
    const same =
      lastSupplierRequestRef.current?.search === debouncedSupplierSearch &&
      lastSupplierRequestRef.current?.page === supplierPage;
    if (same) return;
    lastSupplierRequestRef.current = {
      search: debouncedSupplierSearch,
      page: supplierPage,
    };
    loadSuppliers(debouncedSupplierSearch, supplierPage);
  }, [debouncedSupplierSearch, supplierPage, loadSuppliers]);

  // --- Location (departments) ---
  const [departments, setDepartments] = useState<
    Array<{ id: string; name: string }>
  >([]);
  const [departmentSearch, setDepartmentSearch] = useState('');
  const [departmentPage, setDepartmentPage] = useState(1);
  const [hasMoreDepartments, setHasMoreDepartments] = useState(true);
  const [isLoadingDepartments, setIsLoadingDepartments] = useState(false);
  const [departmentsError, setDepartmentsError] = useState(false);

  const debouncedDepartmentSearch = useDebounce(departmentSearch, DEBOUNCE_MS);

  useEffect(() => {
    setDepartmentPage(1);
  }, [debouncedDepartmentSearch]);

  const departmentInFlightRef = useRef<string | null>(null);
  const loadDepartments = useCallback(async (search = '', page = 1) => {
    const key = `dept-${search}-${page}`;
    if (departmentInFlightRef.current === key) return;
    departmentInFlightRef.current = key;
    try {
      setIsLoadingDepartments(true);
      setDepartmentsError(false);
      const response = await assetService.getDepartmentsDropdown(
        search,
        undefined,
        undefined,
        page,
        20
      );
      if (page === 1) setDepartments(response);
      else setDepartments((prev) => [...prev, ...response]);
      setHasMoreDepartments(response.length === 20);
    } catch (e) {
      setDepartmentsError(true);
    } finally {
      setIsLoadingDepartments(false);
      departmentInFlightRef.current = null;
    }
  }, []);

  const lastDepartmentRequestRef = useRef<{
    search: string;
    page: number;
  } | null>(null);
  useEffect(() => {
    const same =
      lastDepartmentRequestRef.current?.search === debouncedDepartmentSearch &&
      lastDepartmentRequestRef.current?.page === departmentPage;
    if (same) return;
    lastDepartmentRequestRef.current = {
      search: debouncedDepartmentSearch,
      page: departmentPage,
    };
    loadDepartments(debouncedDepartmentSearch, departmentPage);
  }, [debouncedDepartmentSearch, departmentPage, loadDepartments]);

  // --- Financial (depreciation status) ---
  const {
    data: depreciationStatusOptions = [],
    isLoading: isDepreciationStatusLoading,
    isError: isDepreciationStatusError,
  } = useGetDepreciationStatusQuery();

  useEffect(() => {
    if ((edit && assetData) || (isWorkflowEdit && assetData)) {
      dispatch(
        setAssetForm({
          asset_name: assetData.asset_name,
          asset_tag: assetData.asset_tag,
          serial_number: assetData.serial_number,
          asset_category: assetData.asset_category,
          asset_condition: assetData.asset_condition,
          parent_asset: assetData.parent_asset,
          asset_status: assetData.asset_status,
          rfid_epc_id: assetData.rfid_epc_id,
          images:
            assetData.images_detail && assetData.images_detail.length > 0
              ? assetData.images_detail
              : [],

          manufacturer: assetData.manufacturer,
          model: assetData.model,
          purchase_value: assetData.purchase_value,
          current_value: assetData.current_value,
          purchase_date: assetData.purchase_date,
          vendor: assetData?.purchase_info_detail?.vendor,
          invoice_date: assetData?.purchase_info_detail?.invoice_date,
          invoice_number: assetData?.purchase_info_detail?.invoice_number,

          location: assetData.location,
          department: assetData.department,
          assigned_to: assetData.assigned_to,

          tag_ids: assetData.tag_ids,

          warranties: (() => {
            // The asset API returns warranties_detail as the latest warranty (single object or null)
            const warrantyData = assetData.warranties_detail;
            if (!warrantyData) return [];

            return [warrantyData].map((w: any) => ({
              warranty_from: w.warranty_from,
              warranty_to: w.warranty_to,
              amc_vendor: w.amc_vendor,
              warranty_vendor: w.warranty_vendor,
              insurance_start_date: w.insurance_start_date,
              insurance_end_date: w.insurance_end_date,
              amc_start_date: w.amc_start_date,
              amc_end_date: w.amc_end_date,
              warrantyDocument:
                w.documents_detail && w.documents_detail.length > 0
                  ? w.documents_detail[0]
                  : null,
            }));
          })(),

          depreciation_rate:
            assetData?.financial_info_detail?.depreciation_rate ??
            assetData?.financial_info?.depreciation_rate,
          depreciation_start_date:
            assetData?.financial_info_detail?.depreciation_start_date ??
            assetData?.financial_info?.depreciation_start_date,
          residual_value: assetData?.financial_info_detail?.residual_value ??
           assetData?.financial_info?.residual_value,
          depreciation_status:
            assetData?.financial_info_detail?.depreciation_status ??
            assetData?.financial_info?.depreciation_status,
          acc_depreciation: assetData?.financial_info_detail?.acc_depreciation ??
            assetData?.financial_info?.acc_depreciation,
          expected_date: assetData?.financial_info_detail?.expected_date ??
            assetData?.financial_info?.expected_date,

          otherInformation: assetData.otherInformation,
          integration: assetData.integration,
          documentDetail: assetData.documentDetail,
        })
      );

      // Load existing custom form data
      if (assetData.custom_fields) {
        setCustomFormData(assetData.custom_fields);
      }
    }
  }, [edit, isWorkflowEdit, assetData, dispatch]);

  React.useEffect(() => {
    return () => {
      dispatch(resetAssetForm());
      setShowAllErrors(false);
      setApiFieldErrors({});
    };
  }, [dispatch]);

  const validateEntireForm = async (): Promise<boolean> => {
    const allSchemas = [
      assetDetailsSchema,
      purchaseDetailsSchema,
      locationSchema,
      financialInformationSchema,
      warrantyDetailSchema,
      otherInformationSchema,
      integrationSchema,
      documentSchema,
    ];

    const { isValid } = await validateAllSchemas(allSchemas, formState);
    const customFormValid = formSchemaRef.current ? formSchemaRef.current.validate() : true;

    if (!isValid || !customFormValid) {
      showToast('Please fix the validation errors', 'error');
      setShowAllErrors(true);
      return false;
    }

    setShowAllErrors(false);
    return true;
  };

  const handleSubmit = async () => {
    setShowAllErrors(false);

    const valid = await validateEntireForm();
    if (!valid) {
      // Focus on the first error field
      setTimeout(() => {
        const firstErrorField = document.querySelector(
          '[data-has-error="true"]'
        );
        if (firstErrorField) {
          (firstErrorField as HTMLElement).focus();
        }
      }, 100);
      return;
    }

    try {
      // Clear any server errors from a previous failed attempt now that
      // we're genuinely resubmitting; they'll be repopulated below if
      // this attempt fails again.
      setApiFieldErrors({});

      const fd = new FormData();

      formState.asset_tag && fd.append('asset_tag', formState.asset_tag);
      fd.append('asset_name', formState.asset_name);
      fd.append('company', company_ID);
      fd.append('asset_category', formState.asset_category);
      fd.append('asset_condition', formState.asset_condition || '');
      fd.append('asset_status', formState.asset_status);
      fd.append('serial_number', formState.serial_number || '');
      // Send null instead of empty string for RFID EPC ID to avoid constraint violations
      if (formState.rfid_epc_id && formState.rfid_epc_id.trim() !== '') {
        fd.append('rfid_epc_id', formState.rfid_epc_id.trim());
      } else if (edit || isWorkflowEdit) {
        // In edit/workflow-edit flows, explicitly clear existing RFID EPC ID when user deletes it
        fd.append('rfid_epc_id', '');
      }
      fd.append('parent_asset', formState.parent_asset || '');

      // Handle images and image_ids separately
      const imageIds: string[] = [];
      
      if (formState.images.length > 0) {
        formState.images.forEach((file) => {
          if (file instanceof File) {
            fd.append('images', file);
          } else if (file && typeof file === 'object' && 'id' in file) {
            // Collect existing image IDs into array
            imageIds.push(file.id);
          }
        });
      } else {
        fd.append('images', '[]');
      }

      // Append image_ids as JSON array if there are any existing images
      if (imageIds.length > 0) {
        fd.append('image_ids', JSON.stringify(imageIds));
      }

      fd.append('manufacturer', formState.manufacturer || '');
      fd.append('model', formState.model || '');
      if (formState.purchase_value != null) {
        fd.append('purchase_value', formState.purchase_value.toString());
      }

      if (formState.current_value != null) {
        fd.append('current_value', formState.current_value.toString());
      }
      if (formState.purchase_date != null) {
        fd.append('purchase_date', formState.purchase_date.toString());
      }

      fd.append(
        'purchase_info',
        JSON.stringify({
          vendor: formState.vendor || '',
          invoice_date: formState.invoice_date || null,
          invoice_number: formState.invoice_number || '',
        })
      );

      fd.append('location', formState.location);
      fd.append('department', formState.department || '');
      fd.append('assigned_to', formState.assigned_to || '');

      /** warranty */
      fd.append(
        'warranties',
        JSON.stringify(
          formState.warranties.map((w: Warranties) => ({
            warranty_from: w.warranty_from || null,
            warranty_to: w.warranty_to || null,
            amc_vendor: w.amc_vendor,
            warranty_vendor: w.warranty_vendor,
            insurance_start_date: w.insurance_start_date || null,
            insurance_end_date: w.insurance_end_date || null,
            amc_start_date: w.amc_start_date || null,
            amc_end_date: w.amc_end_date || null,
          }))
        )
      );

      const warrantyDocumentIds: string[] = [];
      formState.warranties.forEach((doc) => {
        if (doc.warrantyDocument instanceof File) {
          fd.append('warranties_documents', doc.warrantyDocument);
        } else if (
          doc.warrantyDocument &&
          typeof doc.warrantyDocument === 'object' &&
          'id' in doc.warrantyDocument
        ) {
          warrantyDocumentIds.push(doc.warrantyDocument.id);
        }
      });

      if (warrantyDocumentIds.length > 0) {
        fd.append('document_ids', JSON.stringify(warrantyDocumentIds));
      }

      fd.append(
        'financial_info',
        JSON.stringify({
          depreciation_rate: formState.depreciation_rate,
          depreciation_start_date: formState.depreciation_start_date || null,
          residual_value: formState.residual_value,
          depreciation_status: formState.depreciation_status,
          acc_depreciation: formState.acc_depreciation,
          expected_date: formState.expected_date || null,
        })
      );

      // Add custom form data
      if (Object.keys(customFormData).length > 0) {
        fd.append('custom_fields', JSON.stringify(customFormData));
      }

      // fd.append("otherInformation",JSON.stringify(formState.otherInformation));
      // fd.append("integration",JSON.stringify(formState.integration));

      // formState.documentDetail.forEach((doc, index) => {
      //   fd.append('document_type', doc.documentType);
      //   fd.append('document_tag', JSON.stringify(doc.documentTags));
      //   if (doc.documentName) {
      //     fd.append('documents', doc.documentName);
      //   }
      // });

      if (edit && assetData) {
        await updateAsset({ id: assetData.id, asset: fd }).unwrap();
        backToListing();
      } else if (isWorkflowEdit && workflowTransaction) {
        await updateTransaction({
          id: workflowTransaction,
          formData: fd,
        }).unwrap();
        setIsEditWorkflow?.(false);
        approvalTaskRefetch?.();
      } else {
        await createAsset(fd).unwrap();
        toListing();
      }

      dispatch(resetAssetForm());
    } catch (err) {
      const { fieldErrors, message } = parseApiError(err);

      if (Object.keys(fieldErrors).length > 0) {
        const customPrefix = 'custom_fields.';
        const customErrors: Record<string, string> = {};
        const systemErrors: Record<string, string> = {};

        Object.entries(fieldErrors).forEach(([key, msg]) => {
          if (key.startsWith(customPrefix)) {
            customErrors[key.slice(customPrefix.length)] = msg;
          } else {
            systemErrors[key] = msg;
          }
        });

        setApiFieldErrors(systemErrors);
        if (Object.keys(customErrors).length > 0) {
          setCustomFormErrors((prev) => ({ ...prev, ...customErrors }));
        }
        showToast(message || 'Please fix the highlighted errors and try again', 'error');
      } else {
        showToast(message || 'Submission failed', 'error');
      }
    }
  };

  const handleCancel = () => {
    if (isWorkflowEdit) {
      setIsEditWorkflow?.(false);
    } else {
      if (!edit) {
        dispatch(resetAssetForm());
        dispatch(setFormResetTrigger());
      }
      setShowAllErrors(false);
      backToListing();
    }
  };

  // Show loading screen until form schema and system fields are ready
  const isFormReady = !isLoadingContentTypes && !isLoadingFormSchema && isSystemFieldsLoaded;

  if (!isFormReady) {
    return (
      <div className={`appWrapper ${styles.addAssetContainer}`}>
        <h3 className="pageTitle">{edit ? 'Update Asset' : 'Add Asset'}</h3>
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '400px',
          flexDirection: 'column',
          gap: '16px'
        }}>
          <CircularProgress size={40} />
          <Typography variant="h6" color="text.secondary">
            Loading form configuration...
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {isLoadingContentTypes && 'Loading content types...'}
            {isLoadingFormSchema && 'Loading form schema...'}
            {!isLoadingContentTypes && !isLoadingFormSchema && !isSystemFieldsLoaded && 'Initializing system fields...'}
          </Typography>
        </div>
      </div>
    );
  }

  return (
    <div className={`appWrapper ${styles.addAssetContainer}`}>
      <h3 className="pageTitle">{edit ? 'Update Asset' : 'Add Asset'}</h3>

      <div className={styles.singlePageForm}>
        <div className={styles.formContent}>
          <AssetDetail
            modifiable={modifiable}
            isWorkflowEdit={isWorkflowEdit}
            showAllErrors={showAllErrors}
            userList={allUsers}
            isLoadingUsers={isUsersLoading}
            isUsersError={isUsersError}
            userSearch={userSearch}
            onUserSearchChange={setUserSearch}
            onUserScrollEnd={() => {
              if (hasMoreUsers && !isUsersLoading)
                setUserPage((prev) => prev + 1);
            }}
            categoryTree={categoryTree}
            categorySearch={categorySearch}
            onCategorySearchChange={setCategorySearch}
            isCategoriesLoading={isCategoriesLoading}
            isCategoriesFetching={isCategoriesFetching}
            isCategoriesError={isCategoriesError}
            refetchCategories={refetchCategories}
            locationTree={locationTree}
            locationSearch={locationSearch}
            onLocationSearchChange={setLocationSearch}
            isLocationsLoading={isLocationsLoading}
            isLocationsFetching={isLocationsFetching}
            isLocationsError={isLocationsError}
            refetchLocations={refetchLocations}
            assetStatusOptions={assetStatusOptions}
            statusSearch={statusSearch}
            onStatusSearchChange={setStatusSearch}
            statusPage={statusPage}
            setStatusPage={setStatusPage}
            isAssetStatusLoading={isAssetStatusLoading}
            isAssetStatusFetching={isAssetStatusFetching}
            isAssetStatusError={isAssetStatusError}
            hasMoreStatuses={hasMoreStatuses}
            assetConditionsOptions={assetConditionsOptions}
            conditionSearch={conditionSearch}
            onConditionSearchChange={setConditionSearch}
            conditionPage={conditionPage}
            setConditionPage={setConditionPage}
            isAssetConditionsLoading={isAssetConditionsLoading}
            isAssetConditionsFetching={isAssetConditionsFetching}
            isAssetConditionsError={isAssetConditionsError}
            hasMoreConditions={hasMoreConditions}
            parentAssetOptions={parentAssetOptions}
            assetSearch={assetSearch}
            onAssetSearchChange={setAssetSearch}
            assetPage={assetPage}
            setAssetPage={setAssetPage}
            assetLoading={assetLoading}
            assetFetching={assetFetching}
            assetError={assetError}
            hasMoreAssets={hasMoreAssets}
            systemFieldsConfig={systemFieldsConfig}
            apiErrors={nonArrayApiErrors}
          />
          <PurchaseDetail
            modifiable={modifiable}
            isWorkflowEdit={isWorkflowEdit}
            showAllErrors={showAllErrors}
            userList={allUsers}
            isLoadingUsers={isUsersLoading}
            isUsersError={isUsersError}
            userSearch={userSearch}
            onUserSearchChange={setUserSearch}
            onUserScrollEnd={() => {
              if (hasMoreUsers && !isUsersLoading)
                setUserPage((prev) => prev + 1);
            }}
            manufacturerData={manufacturerData}
            manufacturerSearch={manufacturerSearch}
            onManufacturerSearchChange={setManufacturerSearch}
            manufacturerPage={manufacturerPage}
            setManufacturerPage={setManufacturerPage}
            isLoadingManufacturers={isLoadingManufacturers}
            hasMoreManufacturers={hasMoreManufacturers}
            manufacturersError={manufacturersError}
            refetchManufacturers={refetchManufacturers}
            loadManufacturers={loadManufacturers}
            modelList={modelList}
            modelSearch={modelSearch}
            onModelSearchChange={setModelSearch}
            modelPage={modelPage}
            setModelPage={setModelPage}
            isLoadingModels={isLoadingModels}
            hasMoreModels={hasMoreModels}
            modelsError={modelsError}
            refetchModels={refetchModels}
            loadModels={loadModels}
            supplierData={supplierData}
            supplierSearch={supplierSearch}
            onSupplierSearchChange={setSupplierSearch}
            supplierPage={supplierPage}
            setSupplierPage={setSupplierPage}
            isLoadingSuppliers={isLoadingSuppliers}
            hasMoreSuppliers={hasMoreSuppliers}
            suppliersError={suppliersError}
            loadSuppliers={loadSuppliers}
            systemFieldsConfig={systemFieldsConfig}
            apiErrors={nonArrayApiErrors}
          />
          <Location
            modifiable={modifiable}
            isWorkflowEdit={isWorkflowEdit}
            showAllErrors={showAllErrors}
            userList={allUsers}
            isLoadingUsers={isUsersLoading}
            isUsersError={isUsersError}
            userSearch={userSearch}
            onUserSearchChange={setUserSearch}
            onUserScrollEnd={() => {
              if (hasMoreUsers && !isUsersLoading)
                setUserPage((prev) => prev + 1);
            }}
            departments={departments}
            departmentSearch={departmentSearch}
            onDepartmentSearchChange={setDepartmentSearch}
            departmentPage={departmentPage}
            setDepartmentPage={setDepartmentPage}
            isLoadingDepartments={isLoadingDepartments}
            hasMoreDepartments={hasMoreDepartments}
            departmentsError={departmentsError}
            loadDepartments={loadDepartments}
            systemFieldsConfig={systemFieldsConfig}
            apiErrors={nonArrayApiErrors}
          />
          <FinancialInformation
            modifiable={modifiable}
            isWorkflowEdit={isWorkflowEdit}
            showAllErrors={showAllErrors}
            depreciationStatusOptions={depreciationStatusOptions}
            isDepreciationStatusLoading={isDepreciationStatusLoading}
            isDepreciationStatusError={isDepreciationStatusError}
            systemFieldsConfig={systemFieldsConfig}
            apiErrors={nonArrayApiErrors}
          />
          <WarrantyDetails
            modifiable={modifiable}
            isWorkflowEdit={isWorkflowEdit}
            showAllErrors={showAllErrors}
            supplierData={supplierData}
            supplierSearch={supplierSearch}
            onSupplierSearchChange={setSupplierSearch}
            supplierPage={supplierPage}
            setSupplierPage={setSupplierPage}
            isLoadingSuppliers={isLoadingSuppliers}
            hasMoreSuppliers={hasMoreSuppliers}
            loadSuppliers={loadSuppliers}
            systemFieldsConfig={systemFieldsConfig}
            apiErrors={warrantyApiErrors}
          />
          
          {/* Custom Forms Section */}
          {assetContentTypeId ? (
            <FormSchemaRenderer
              ref={formSchemaRef}
              contentTypeId={assetContentTypeId}
              formData={customFormData}
              onChange={setCustomFormData}
              errors={customFormErrors}
              onErrorsChange={setCustomFormErrors}
              disabled={isLoading || updateLoading}
              onSystemFieldsLoaded={handleSystemFieldsLoaded}
            />
          ) : (contentTypesError || formSchemaError) ? (
            <div style={{ padding: '20px', color: '#f44336' }}>
              Failed to load custom forms configuration
            </div>
          ) : null}
          
          {/* <OtherInformation modifiable={modifiable} isWorkflowEdit={isWorkflowEdit}/> */}
          {/* <Integration modifiable={modifiable} isWorkflowEdit={isWorkflowEdit}/> */}
          {/* <Documents modifiable={modifiable} isWorkflowEdit={isWorkflowEdit}/> */}
        </div>

        <div className={isWorkflowEdit ? styles.relativeFooter : styles.stickyFooter}>
          <Button variant="outlined" onClick={handleCancel}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSubmit}
            disabled={isLoading || updateLoading}
            className="button button__solid--primary"
          >
            {isLoading || updateLoading ? (
              <CircularProgress size={24} />
            ) : edit ? (
              'Update Asset'
            ) : (
              'Save Asset'
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default AssetCreate;
