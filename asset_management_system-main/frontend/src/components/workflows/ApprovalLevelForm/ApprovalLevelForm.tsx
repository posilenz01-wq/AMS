import {
  Alert,
  Box,
  Button,
  CircularProgress,
  FormControlLabel,
  Stack,
  Switch,
  TextField
} from '@mui/material';
import React, { useEffect, useState, useRef } from 'react';
import {
  ApprovalLevel,
  ApprovalLevelCreateInput,
  ApprovalLevelUpdateInput,
  useCreateApprovalLevelMutation,
  useGetRolesQuery,
  useUpdateApprovalLevelMutation
} from '../../../store/api/workflowApprovalApi';
import { useGetFieldMetadataQuery } from '@/store/api/workflowConditionApi';
import AutoCompleteSelect, { AutocompleteOption } from '@/components/common/AutoCompleteSelect/AutoCompleteSelect';
import styles from '../../../pages/AssetManagement/AssetCreate/AssetCreate.module.scss';
import userService from '../../../services/userService';
import { useDebounce } from '../../../hooks/useDebounce';
import { parseApiError } from '@/utils/apiFieldErrors';

// Backend field name -> local form error key
const API_TO_FORM_FIELD: Record<string, string> = {
  user_role: 'userRole',
  specific_user: 'specificUser',
  reminder_sla_value: 'reminderSlaValue',
  escalation_sla_value: 'escalationSlaValue',
};

interface ApprovalLevelFormProps {
  workflowTemplateId: string;
  workflowTemplateEntityType: string;
  workflowTemplateEventType: string;
  approvalLevel?: ApprovalLevel;
  isEdit?: boolean;
  onSave: () => void;
  onCancel: () => void;
}

interface ModifiableField {
  label: string;
  name: string;
}


const notModifiable: string[] = ['asset_transfer', 'asset_disposal'];
const DEBOUNCE_MS = 350;

interface UserOption {
  id: string;
  name: string;
  email: string;
}

const ApprovalLevelForm: React.FC<ApprovalLevelFormProps> = ({
  workflowTemplateId,
  workflowTemplateEntityType,
  workflowTemplateEventType,
  approvalLevel,
  isEdit = false,
  onSave,
  onCancel
}) => {
  // Form state
  const [approvalMode, setApprovalMode] = useState<'user_role' | 'specific_user'>(
    approvalLevel?.approval_mode || 'user_role'
  );
  // Approval type is now static and always 'sequential'
  const approvalType = 'sequential';
  const [userRole, setUserRole] = useState<string>(approvalLevel?.user_role || '');
  const [reminderSlaValue, setReminderSlaValue] = useState<number | ''>(
    approvalLevel?.reminder_sla_value || 24
  );
  const [reminderSlaUnit, setReminderSlaUnit] = useState<'minutes' | 'hours' | 'days'>(
    approvalLevel?.reminder_sla_unit || 'hours'
  );
  const [escalationSlaValue, setEscalationSlaValue] = useState<number | ''>(
    approvalLevel?.escalation_sla_value || 48
  );
  const [escalationSlaUnit, setEscalationSlaUnit] = useState<'minutes' | 'hours' | 'days'>(
    approvalLevel?.escalation_sla_unit || 'hours'
  );
  const [approvalRequired, setApprovalRequired] = useState<boolean>(
    approvalLevel?.approval_required !== undefined ? approvalLevel.approval_required : true
  );
  const [description, setDescription] = useState<string>(approvalLevel?.description || '');
  const [specificUser, setSpecificUser] = useState<string>(
    approvalLevel?.specific_user || ''
  );
  const [modifiableFields, setModifiableFields] = useState<ModifiableField[]>([]);
  
  // User pagination and search state
  const [users, setUsers] = useState<UserOption[]>([]);
  // FIX: Separate fetching indicator from the dropdown's "loading" prop.
  // We use isFetchingUsers only internally; the dropdown gets a stable `loading`
  // that is only true while there are truly no options yet (initial load).
  const [isFetchingUsers, setIsFetchingUsers] = useState<boolean>(false);
  const [isInitialUserLoad, setIsInitialUserLoad] = useState<boolean>(true);
  // True while a search-triggered fetch is in flight (list is empty due to clear)
  const [isSearching, setIsSearching] = useState<boolean>(false);
  const [userSearch, setUserSearch] = useState('');
  const [userPage, setUserPage] = useState(1);
  const [hasMoreUsers, setHasMoreUsers] = useState(true);
  const [shouldFetchUsers, setShouldFetchUsers] = useState(false);
  
  // Validation state
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string>('');
  
  // API queries
  const { data: roles } = useGetRolesQuery();
  const { data: fieldsList, isLoading: isLoadingAllFields, isFetching: fetchingFields } = useGetFieldMetadataQuery(
    {entity_type: workflowTemplateEntityType, event_type: workflowTemplateEventType},
    {skip: !workflowTemplateEntityType || !workflowTemplateEventType}
  );
  
  // API mutations
  const [createApprovalLevel, { isLoading: isCreating }] = useCreateApprovalLevelMutation();
  const [updateApprovalLevel, { isLoading: isUpdating }] = useUpdateApprovalLevelMutation();

  const fields = React.useMemo(() => {
    if (Array.isArray(fieldsList) && fieldsList.length > 0) {
      return fieldsList.map((f) => ({ label: f.label, name: f.name }));
    }
    return [];
  }, [fieldsList]);

  useEffect(() => {
    if (isEdit && fields.length > 0 && approvalLevel?.modifiable_fields) {
      const preloaded = fields.filter(f =>
        approvalLevel.modifiable_fields.includes(f.name)
      );
      setModifiableFields(preloaded);
    }
  }, [isEdit, approvalLevel, fields]);

  // Debounce user search
  const debouncedUserSearch = useDebounce(userSearch, DEBOUNCE_MS);
  const userSearchRef = useRef(debouncedUserSearch);

  // Trigger initial user fetch on component mount
  useEffect(() => {
    setShouldFetchUsers(true);
  }, []);

  useEffect(() => {
    // Don't fetch until component has mounted
    if (!shouldFetchUsers) return;

    const searchChanged = debouncedUserSearch !== userSearchRef.current;
    userSearchRef.current = debouncedUserSearch;

    // If search changed and we're not on page 1, reset to page 1.
    // This will trigger the effect again with page=1.
    if (searchChanged && userPage !== 1) {
      setUserPage(1);
      setUsers([]);
      return;
    }

    // Clear list immediately when search changes (already on page 1)
    // and mark as searching so the dropdown shows a spinner instead of "no options"
    if (searchChanged) {
      setUsers([]);
      setIsSearching(true);
    }

    let cancelled = false;
    const fetchUsers = async () => {
      // FIX: Use isFetchingUsers internally — do NOT set it true before the
      // async call starts when a search change triggers it, because that would
      // cause the dropdown's `disabled` prop to flip and close the popover.
      // We only mark fetching after state is already settled.
      setIsFetchingUsers(true);
      try {
        // "Specific user" approver must have an actual AMS login — fetch
        // only users with application access enabled (server-side filtered
        // via HasAppAccessFilterBackend), rather than the full /users/ list.
        const response = await userService.fetchAppAccessUsersDropdown({
          page: userPage,
          limit: 10,
          search: debouncedUserSearch || undefined,
        });
        if (cancelled) return;
        const userOptions: UserOption[] = response.results.map(user => ({
          id: user.id,
          // The app-access dropdown endpoint returns only `id` and a
          // server-built `name` (first + last name, or username) — it
          // does not include `first_name` / `last_name`.
          name: user.name,
          email: user.email,
        }));
        setUsers(prev => userPage === 1 ? userOptions : [...prev, ...userOptions]);
        setHasMoreUsers(response.next !== null);
        setIsInitialUserLoad(false);
        setIsSearching(false);
      } catch (error) {
        if (!cancelled) console.error('Error fetching users:', error);
      } finally {
        if (!cancelled) { setIsFetchingUsers(false); setIsSearching(false); }
      }
    };
    fetchUsers();
    return () => { cancelled = true; };
  }, [userPage, debouncedUserSearch, shouldFetchUsers]);

  // Prepare options for AutoCompleteSelect
  const approvalModeOptions: AutocompleteOption[] = [
    { label: 'User Role', value: 'user_role' },
    { label: 'Specific User', value: 'specific_user' }
  ];


  const roleOptions: AutocompleteOption[] = React.useMemo(() => {
    return roles?.map(role => ({
      label: `${role.name} ${role.user_count !== undefined ? `(${role.user_count} users)` : ''}`,
      value: role.id
    })) || [];
  }, [roles]);

  const userOptions: AutocompleteOption[] = React.useMemo(() => {
    return users.map(user => ({
      label: user.name,
      value: user.id
    }));
  }, [users]);

  const slaUnitOptions: AutocompleteOption[] = [
    { label: 'Minutes', value: 'minutes' },
    { label: 'Hours', value: 'hours' },
    { label: 'Days', value: 'days' }
  ];

  const fieldOptions: AutocompleteOption[] = React.useMemo(() => {
    return fields.map(field => ({
      label: field.label,
      value: field.name
    }));
  }, [fields]);
  
  // Validate form
  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};
    
    if (approvalMode === 'user_role' && !userRole) {
      newErrors.userRole = 'User role is required';
    }
    
    if (approvalMode === 'specific_user' && !specificUser) {
      newErrors.specificUser = 'Specific user is required';
    }
    
    if (reminderSlaValue === '') {
      newErrors.reminderSlaValue = 'Reminder SLA value is required';
    } else if (typeof reminderSlaValue === 'number' && reminderSlaValue <= 0) {
      newErrors.reminderSlaValue = 'Reminder SLA value must be greater than 0';
    }
    
    if (escalationSlaValue === '') {
      newErrors.escalationSlaValue = 'Escalation SLA value is required';
    } else if (typeof escalationSlaValue === 'number' && escalationSlaValue <= 0) {
      newErrors.escalationSlaValue = 'Escalation SLA value must be greater than 0';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleFieldChange = (selectedValues: string | string[]) => {
    const selectedFields = fields.filter(field => 
      (selectedValues as string[]).includes(field.name)
    );
    setModifiableFields(selectedFields);
  };
    
  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const modifiable = modifiableFields.map((m) => m.name);

    if (!validateForm()) {
      return;
    }

    setSubmitError('');

    try {
      if (isEdit && approvalLevel) {
        const updateData: ApprovalLevelUpdateInput = {
          approval_mode: approvalMode,
          approval_type: approvalType,
          user_role: approvalMode === 'user_role' ? userRole : undefined,
          specific_user: approvalMode === 'specific_user' ? specificUser : undefined,
          reminder_sla_value: Number(reminderSlaValue),
          reminder_sla_unit: reminderSlaUnit,
          escalation_sla_value: Number(escalationSlaValue),
          escalation_sla_unit: escalationSlaUnit,
          approval_required: approvalRequired,
          description: description,
          modifiable_fields: modifiable
        };
        
        await updateApprovalLevel({
          id: approvalLevel.id,
          workflowTemplateId: workflowTemplateId,
          approvalLevel: updateData
        }).unwrap();
      } else {
        const createData: ApprovalLevelCreateInput = {
          workflow_template: workflowTemplateId,
          description: description,
          approval_mode: approvalMode,
          approval_type: approvalType,
          user_role: approvalMode === 'user_role' ? userRole : undefined,
          specific_user: approvalMode === 'specific_user' ? specificUser : undefined,
          reminder_sla_value: Number(reminderSlaValue),
          reminder_sla_unit: reminderSlaUnit,
          escalation_sla_value: Number(escalationSlaValue),
          escalation_sla_unit: escalationSlaUnit,
          approval_required: approvalRequired,
          modifiable_fields: modifiable
        };
        
        await createApprovalLevel(createData).unwrap();
      }
      
      onSave();
    } catch (err: unknown) {
      console.error('Error saving approval level:', err);
      const { fieldErrors, message } = parseApiError(err);
      const mapped: Record<string, string> = {};
      Object.entries(fieldErrors).forEach(([apiField, msg]) => {
        const formField = API_TO_FORM_FIELD[apiField];
        if (formField) mapped[formField] = msg;
      });
      if (Object.keys(mapped).length > 0) {
        setErrors((prev) => ({ ...prev, ...mapped }));
      } else {
        setSubmitError(message || 'Failed to save approval level. Please try again.');
      }
    }
  };
  
  const isLoading = isCreating || isUpdating;
  
  return (
    <div className={styles.AssetStepsContainer}>
      <form onSubmit={handleSubmit} noValidate>
        <h4 className={styles.pageTitle}>
          {isEdit ? 'Edit Approval Level' : 'Add Approval Level'}
        </h4>

        {submitError && (
          <Alert severity="error" sx={{ mb: 2 }}>{submitError}</Alert>
        )}

        {/* Approval Configuration Section */}
        <div className={styles.formContainer}>
          <div className={styles.formFields}>
            <label>Approval Mode *</label>
            <AutoCompleteSelect
              fullwidth
              options={approvalModeOptions}
              value={approvalMode}
              onChange={(value) => setApprovalMode(value as 'user_role' | 'specific_user')}
              placeholder="Select approval mode"
              disabled={isLoading}
            />
          </div>

          {approvalMode === 'user_role' && (
            <div className={styles.formFields}>
              <label>User Role {errors.userRole && <span style={{ color: '#d32f2f' }}>*</span>}</label>
              <AutoCompleteSelect
                fullwidth
                options={roleOptions}
                value={userRole}
                onChange={(value) => setUserRole(value as string)}
                placeholder="Select a role"
                disabled={isLoading}
              />
              {errors.userRole && (
                <p style={{ color: '#d32f2f', fontSize: '12px', margin: '4px 0 0 0' }}>
                  {errors.userRole}
                </p>
              )}
            </div>
          )}
          
          {approvalMode === 'specific_user' && (
            <div className={styles.formFields}>
              <label>Specific User {errors.specificUser && <span style={{ color: '#d32f2f' }}>*</span>}</label>
              <AutoCompleteSelect
                fullwidth
                options={userOptions}
                value={specificUser}
                onChange={(value) => {
                  setSpecificUser(value as string);
                  if (errors.specificUser) {
                    setErrors(prev => ({ ...prev, specificUser: '' }));
                  }
                }}
                placeholder="Select a user"
                // FIX: Only show loading spinner on the very first load when there
                // are no options yet. Once options are loaded (or user is searching),
                // keep loading=false so the dropdown stays open and stable.
                loading={(isInitialUserLoad && isFetchingUsers) || isSearching}
                // FIX: Never disable the dropdown while background fetching is
                // happening — disabling causes the popover to unmount and close.
                // Only disable when the whole form is submitting.
                disabled={isLoading}
                searchable
                searchValue={userSearch}
                onSearchChange={(value) => {
                  // FIX: Only update the search string — do NOT call setLoadingUsers(true)
                  // here. Doing so caused the dropdown to close because the `disabled`
                  // prop flipped to true mid-interaction. The actual fetch + loading
                  // state is handled inside the useEffect after debounce settles.
                  setUserSearch(value);
                }}
                onScrollEnd={() => {
                  if (hasMoreUsers && !isFetchingUsers) {
                    setUserPage(prev => prev + 1);
                  }
                }}
              />
              {errors.specificUser && (
                <p style={{ color: '#d32f2f', fontSize: '12px', margin: '4px 0 0 0' }}>
                  {errors.specificUser}
                </p>
              )}
            </div>
          )}

        </div>
        
        {/* SLA Configuration Section */}
        <div className={styles.formContainer}>
          <div className={styles.formFields}>
            <label>Reminder SLA {errors.reminderSlaValue && <span style={{ color: '#d32f2f' }}>*</span>}</label>
            <Stack direction="row" spacing={2}>
              <TextField
                type="number"
                value={reminderSlaValue}
                onChange={(e) => setReminderSlaValue(e.target.value ? Number(e.target.value) : '')}
                disabled={isLoading}
                error={!!errors.reminderSlaValue}
                inputProps={{ min: 1 }}
                size="small"
                sx={{ flex: 1 }}
                placeholder="24"
              />
              <Box sx={{ minWidth: 120 }}>
                <AutoCompleteSelect
                  fullwidth
                  options={slaUnitOptions}
                  value={reminderSlaUnit}
                  onChange={(value) => setReminderSlaUnit(value as 'minutes' | 'hours' | 'days')}
                  disabled={isLoading}
                />
              </Box>
            </Stack>
            {errors.reminderSlaValue && (
              <p style={{ color: '#d32f2f', fontSize: '12px', margin: '4px 0 0 0' }}>
                {errors.reminderSlaValue}
              </p>
            )}
            {!errors.reminderSlaValue && (
              <p style={{ color: '#576473', fontSize: '12px', margin: '4px 0 0 0' }}>
                Time before sending a reminder to the approver
              </p>
            )}
          </div>
          
          <div className={styles.formFields}>
            <label>Escalation SLA {errors.escalationSlaValue && <span style={{ color: '#d32f2f' }}>*</span>}</label>
            <Stack direction="row" spacing={2}>
              <TextField
                type="number"
                value={escalationSlaValue}
                onChange={(e) => setEscalationSlaValue(e.target.value ? Number(e.target.value) : '')}
                disabled={isLoading}
                error={!!errors.escalationSlaValue}
                inputProps={{ min: 1 }}
                size="small"
                sx={{ flex: 1 }}
                placeholder="48"
              />
              <Box sx={{ minWidth: 120 }}>
                <AutoCompleteSelect
                  fullwidth
                  options={slaUnitOptions}
                  value={escalationSlaUnit}
                  onChange={(value) => setEscalationSlaUnit(value as 'minutes' | 'hours' | 'days')}
                  disabled={isLoading}
                />
              </Box>
            </Stack>
            {errors.escalationSlaValue && (
              <p style={{ color: '#d32f2f', fontSize: '12px', margin: '4px 0 0 0' }}>
                {errors.escalationSlaValue}
              </p>
            )}
            {!errors.escalationSlaValue && (
              <p style={{ color: '#576473', fontSize: '12px', margin: '4px 0 0 0' }}>
                Time before escalating the approval task
              </p>
            )}
          </div>
        </div>

        {/* Additional Configuration Section */}
        <div className={styles.formContainer}>
          {!notModifiable.includes(workflowTemplateEntityType) && (
            <div className={styles.formFields}>
              <label>Modifiable Fields</label>
              <AutoCompleteSelect
                fullwidth
                multiple
                options={fieldOptions}
                value={modifiableFields.map(f => f.name)}
                onChange={handleFieldChange}
                placeholder="Select fields"
                loading={isLoadingAllFields || fetchingFields}
                disabled={isLoadingAllFields || fetchingFields || isLoading}
              />
              <p style={{ color: '#576473', fontSize: '12px', margin: '4px 0 0 0' }}>
                Select the fields to be modified by this approval level
              </p>
            </div>
          )}
          
          <div className={styles.formFields}>
            <label>Description</label>
            <TextField
              fullWidth
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              multiline
              rows={3}
              disabled={isLoading}
              size="small"
              placeholder="Provide a description for this approval level"
            />
            <p style={{ color: '#576473', fontSize: '12px', margin: '4px 0 0 0' }}>
              Provide a description for this approval level
            </p>
          </div>

          <div className={styles.formFields}>
            <FormControlLabel
              control={
                <Switch
                  checked={approvalRequired}
                  onChange={(e) => setApprovalRequired(e.target.checked)}
                  disabled={isLoading}
                  color="primary"
                />
              }
              label="Approval Required"
              sx={{
                '& .MuiFormControlLabel-label': {
                  fontSize: '14px',
                  color: '#000000'
                }
              }}
            />
            <p style={{ color: '#576473', fontSize: '12px', margin: '4px 0 0 0' }}>
              If disabled, this level will be skipped during workflow execution
            </p>
          </div>
        </div>
        
        <div style={{ marginTop: '24px', display: 'flex', justifyContent: 'flex-end', gap: '16px' }}>
          <Button
            variant="outlined"
            onClick={onCancel}
            disabled={isLoading}
            sx={{ textTransform: 'none' }}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            color="primary"
            disabled={isLoading}
            className="button button__solid--primary"
            sx={{ textTransform: 'none' }}
          >
            {isLoading ? (
              <CircularProgress size={24} />
            ) : (
              isEdit ? 'Update' : 'Add'
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default ApprovalLevelForm;