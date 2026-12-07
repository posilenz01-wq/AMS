import React, { useState } from 'react';
import {
  TextField,
  Button,
  FormControl,
  Select,
  MenuItem,
  FormHelperText,
  SelectChangeEvent,
} from '@mui/material';
import styles from '../AssetCreate.module.scss';
import Images from '@/assets/Images';
import { integrationSchema, locationSchema } from '../validationSchemas';
import * as yup from 'yup';
import useAppSelector from '@/hooks/useAppSelector';
import useAppDispatch from '@/hooks/useAppDispatch';
import {
  AssetFormState,
  IntegrationDetails,
  updateIntegration,
} from '@/store/slices/assetCreateSlice';
import { isFieldEnabled } from '@/utils/helpers';

interface FieldError {
  [key: string]: string;
}

interface IntegrationProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}

const Integration: React.FC<IntegrationProps> = ({isWorkflowEdit, modifiable}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector(
    (state: { assetCreate: AssetFormState }) => state.assetCreate
  );
  const [rows, setRows] = useState<IntegrationDetails[]>(formState.integration);
  const [errors, setErrors] = useState<FieldError>({});
  const [touched, setTouched] = useState<{ [key: string]: boolean }>({});

  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);
  
  React.useEffect(() => {
    setErrors({});
    setTouched({});
  }, [formResetTrigger]);

  const validateField = async (name: string, value: unknown) => {
    try {
      // Cast the schema to a more specific type to avoid using 'any'
      const schema = yup.reach(integrationSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors((prev) => ({ ...prev, [name]: '' }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors((prev) => ({ ...prev, [name]: error.message }));
      }
    }
  };

  const handleAddRows = () => {
    const updatedRows = [...rows, { farEam: '', systemAssetId: '' }];
    setRows(updatedRows);
    dispatch(updateIntegration(updatedRows));
  };

  const handleRowChange = (
    index: number,
    field: keyof IntegrationDetails,
    value: string
  ) => {
    const updatedRows = rows.map((row, i) =>
      i === index ? { ...row, [field]: value } : row
    );
    setRows(updatedRows);
    dispatch(updateIntegration(updatedRows));
    setTouched((prev) => ({ ...prev, [field]: true }));
    validateField(field, value);
  };

  const handleRemoveRow = (index: number) => {
    if (rows.length < 1 || rows.length === 1) return;
    else {
      const updatedRows = rows.filter((_, i) => i !== index);
      setRows(updatedRows);
      dispatch(updateIntegration(updatedRows));
    }
  };
  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Integration</h4>
      <div className={`${styles.otherInfo} ${styles.rowForm}`}>
        <header className={styles.header}>
          <div className={styles.title}>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">FAR/EAM System</p>
            </div>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">
                Asset ID In That System
              </p>
            </div>
          </div>
          <div className={styles.headButton}>
            <Button
              className="button button__solid--primary"
              onClick={handleAddRows}
            >
              <img src={Images.ADD} alt="Add" width="17" className="mr_5" />
              Add
            </Button>
          </div>
        </header>
        <div className={styles.formFields}>
          {rows.map((row, index) => (
            <div className={`${styles.formRowContainer}`}>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <FormControl
                  fullWidth
                  error={touched.farEam && Boolean(errors.farEam)}
                >
                  <Select
                    name="farEam"
                    value={row.farEam}
                    onChange={(e) => {
                      handleRowChange(index, 'farEam', e.target.value);
                    }}
                    onBlur={(e) => {
                      setTouched((prev) => ({ ...prev, farEam: true }));
                      validateField('farEam', e.target.value);
                    }}
                    disabled={isWorkflowEdit && !isFieldEnabled("farEam", modifiable)}
                  >
                    <MenuItem disabled>
                      {/* <CircularProgress size={20} /> */}
                      Error Loading FAR/EAM Systems
                    </MenuItem>
                  </Select>
                  {touched.farEam && errors.farEam && (
                    <FormHelperText>{errors.farEam}</FormHelperText>
                  )}
                </FormControl>
              </div>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <TextField
                  fullWidth
                  name="systemAssetId"
                  onChange={(e) => {
                    handleRowChange(index, 'systemAssetId', e.target.value);
                  }}
                  variant="outlined"
                  disabled={isWorkflowEdit && !isFieldEnabled("systemAssetId", modifiable)}
                />
              </div>
              <div className={styles.fieldShort}>
                <Button
                  className={styles.removeButton}
                  disableRipple
                  disableElevation
                  onClick={() => {
                    handleRemoveRow(index);
                  }}
                >
                  <img src={Images.DELETE} alt="Delete" width="20" />
                </Button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Integration;
