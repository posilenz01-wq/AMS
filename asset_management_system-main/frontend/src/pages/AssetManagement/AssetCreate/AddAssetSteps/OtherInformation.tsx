import React, { useState } from 'react';
import {
  TextField,
  Button,
  FormControl,
  Select,
  MenuItem,
  CircularProgress,
  FormHelperText,
} from '@mui/material';
import styles from '../AssetCreate.module.scss';
import Images from '@/assets/Images';
import { otherInformationSchema } from '../validationSchemas';
import * as yup from 'yup';
import useAppSelector from '@/hooks/useAppSelector';
import useAppDispatch from '@/hooks/useAppDispatch';
import {
  AssetFormState,
  OtherDetails,
  updateOtherInformation,
} from '@/store/slices/assetCreateSlice';
import { isFieldEnabled } from '@/utils/helpers';

interface FieldError {
  [key: string]: string;
}

interface OtherInformationProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}

const OtherInformation: React.FC<OtherInformationProps> = ({isWorkflowEdit, modifiable}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector(
    (state: { assetCreate: AssetFormState }) => state.assetCreate
  );
  const [rows, setRows] = useState<OtherDetails[]>(formState.otherInformation);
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
      const schema = yup.reach(
        otherInformationSchema,
        name
      ) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors((prev) => ({ ...prev, [name]: '' }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors((prev) => ({ ...prev, [name]: error.message }));
      }
    }
  };

  const handleAddRows = () => {
    const updatedRows = [...rows, { serialNoType: '', serialNo: '' }];
    setRows(updatedRows);
    dispatch(updateOtherInformation(updatedRows));
  };

  const handleRowChange = (
    index: number,
    field: keyof OtherDetails,
    value: string
  ) => {
    const updatedRows = rows.map((row, i) =>
      i === index ? { ...row, [field]: value } : row
    );
    setRows(updatedRows);
    dispatch(updateOtherInformation(updatedRows));
    setTouched((prev) => ({ ...prev, [field]: true }));
    validateField(field, value);
  };

  const handleRemoveRow = (index: number) => {
    if (rows.length < 1 || rows.length === 1) return;
    else {
      const updatedRows = rows.filter((_, i) => i !== index);
      setRows(updatedRows);
      dispatch(updateOtherInformation(updatedRows));
    }
  };

  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Other Information</h4>
      <div className={`${styles.otherInfo} ${styles.rowForm}`}>
        <header className={styles.header}>
          <div className={styles.title}>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">Serial No. Type</p>
            </div>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">Serial No.</p>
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
          {rows.map((rows, index) => (
            <div key={index} className={`${styles.formRowContainer}`}>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <FormControl
                  fullWidth
                  error={touched.location && Boolean(errors.location)}
                >
                  <Select
                    name="serialNoType"
                    value={rows.serialNoType}
                    onChange={(e) => {
                      handleRowChange(index, 'serialNoType', e.target.value);
                    }}
                    onBlur={(e) => {
                      setTouched((prev) => ({ ...prev, serialNoType: true }));
                      validateField('serialNoType', e.target.value);
                    }}
                    disabled={isWorkflowEdit && !isFieldEnabled("serialNoType", modifiable)}
                  >
                    <MenuItem disabled>
                      {/* <CircularProgress size={20} /> */}
                      Error Loading serial.no type ...
                    </MenuItem>
                  </Select>
                  {touched.serialNoType && errors.serialNoType && (
                    <FormHelperText>{errors.serialNoType}</FormHelperText>
                  )}
                </FormControl>
              </div>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <TextField
                  fullWidth
                  name="serialNo"
                  variant="outlined"
                  value={rows.serialNo}
                  onChange={(e) => {
                    handleRowChange(index, 'serialNo', e.target.value);
                  }}
                  onBlur={(e) => {
                    setTouched((prev) => ({ ...prev, serialNo: true }));
                    validateField('serialNo', e.target.value);
                  }}
                  error={touched.serialNo && Boolean(errors.serialNo)}
                  helperText={touched.serialNo && errors.serialNo}
                  disabled={isWorkflowEdit && !isFieldEnabled("serialNo", modifiable)}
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

export default OtherInformation;
