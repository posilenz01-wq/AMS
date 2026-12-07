import React, { useEffect, useState } from 'react';
import {
  Button,
  FormControl,
  FormHelperText,
  MenuItem,
  Select,
} from '@mui/material';
import styles from '../AssetCreate.module.scss';
import Images from '@/assets/Images';
import {
  AssetFormState,
  DocumentDetails,
  updateDocumentDetails,
} from '@/store/slices/assetCreateSlice';
import useAppSelector from '@/hooks/useAppSelector';
import useAppDispatch from '@/hooks/useAppDispatch';
import * as yup from 'yup';
import { documentSchema } from '../validationSchemas';
import { referenceDataApi } from '@/store/api/referenceDataApi';
import { isFieldEnabled } from '@/utils/helpers';

interface FieldError {
  [key: string]: string;
}

interface DocumentsProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}

const Documents: React.FC<DocumentsProps> = ({isWorkflowEdit, modifiable}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector(
    (state: { assetCreate: AssetFormState }) => state.assetCreate
  );
  const [rows, setRows] = useState<DocumentDetails[]>(formState.documentDetail);
  const [errors, setErrors] = useState<Record<number, FieldError>>({});
  const [touched, setTouched] = useState<Record<number, Record<string, boolean>>>({});
  const { data: referenceData, refetch, isLoading } = referenceDataApi.useGetReferenceDataQuery();
  const [documentType, setDocumentType] = useState<{ label: string; value: string }[]>([]);
  const [documentTag, setDocumentTag] = useState<{ label: string; value: string }[]>([]);

  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);
  
  useEffect(() => {
    setErrors({});
    setTouched({});
  }, [formResetTrigger]);

  useEffect(() => {
    if (!referenceData && !isLoading) {
      refetch();
    }
  }, [referenceData, isLoading, refetch]);

  useEffect(() => {
    if(referenceData) {
      setDocumentType(
        referenceData?.documentTypes.map((item: any) => ({
          label: item.name,
          value: item.typeId,
        }))
      );

      setDocumentTag(
        referenceData?.documentTags.map((item: any) => ({
          label: item.name,
          value: item.tagId,
        }))
      );
    }
  }, [referenceData]);

  useEffect(() => {
    if (JSON.stringify(formState.documentDetail) !== JSON.stringify(rows)) {
      setRows(formState.documentDetail);
    }
  }, [formState.documentDetail]);

  const validateField = async (index: number, name: string, value: unknown) => {
    try {
      const schema = yup.reach(documentSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors((prev) => ({
        ...prev,
        [index]: { ...prev[index], [name]: '' },
      }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors((prev) => ({
          ...prev,
          [index]: { ...prev[index], [name]: error.message },
        }));
      }
    }
  };


  const handleAddRows = () => {
    const updatedRows = [
      ...rows,
      { documentType: '', documentTags: [], documentName: null },
    ];
    setRows(updatedRows);
    dispatch(updateDocumentDetails(updatedRows));
  };

  const handleStringFieldChange = (
    index: number,
    field: Exclude<keyof DocumentDetails, 'documentTags' | 'documentName'>,
    value: string
  ) => {
    const updatedRows = rows.map((row, i) =>
      i === index ? { ...row, [field]: value } : row
    );
    setRows(updatedRows);
    dispatch(updateDocumentDetails(updatedRows));
    setTouched((prev) => ({
      ...prev,
      [index]: { ...prev[index], documentType: true },
    }));
    validateField(index, 'documentType' , value);
  };

  const handleTagsFieldChange = (index: number, value: string[]) => {
    const updatedRows = rows.map((row, i) =>
      i === index ? { ...row, documentTags: value } : row
    );
    setRows(updatedRows);
    dispatch(updateDocumentDetails(updatedRows));
    setTouched((prev) => ({
      ...prev,
      [index]: { ...prev[index], documentTags: true },
    }));
    validateField(index, 'documentTags', value);
  };

  const handleFileFieldChange = (index: number, file: File | null) => {
    const updatedRows = rows.map((row, i) =>
      i === index ? { ...row, documentName: file } : row
    );
    setRows(updatedRows);
    dispatch(updateDocumentDetails(updatedRows));
    setTouched((prev) => ({
      ...prev,
      [index]: { ...prev[index], documentName: true },
    }));
    validateField(index, 'documentName', file);
  };

  const handleRemoveRow = (index: number) => {
    if (rows.length <= 1) {
      const clearedRow = {
        documentType: '',
        documentTags: [],
        documentName: null,
      };

      const updatedRows = [clearedRow];
      setRows(updatedRows);
      dispatch(updateDocumentDetails(updatedRows));
      return;
    }
    const updatedRows = rows.filter((_, i) => i !== index);
    setRows(updatedRows);
    dispatch(updateDocumentDetails(updatedRows));
  };
  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Documents</h4>
      <div className={`${styles.otherInfo} ${styles.rowForm}`}>
        <header className={styles.header}>
          <div className={styles.title}>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">Document Type</p>
            </div>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">Document Tags</p>
            </div>
            <div className={styles.headTitle}>
              <p className="text_secondary fs_15 fw_500">Document</p>
            </div>
          </div>
          <div className={styles.headButtonLarge}>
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
            <div
              key={index}
              className={`${styles.formRowContainer} ${styles.formRowContainerLarge}`}
            >
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <FormControl
                  fullWidth
                  error={!!touched[index]?.documentType && !!errors[index]?.documentType}
                >
                  <Select
                    name="documentType"
                    value={row.documentType}
                    MenuProps={{
                      disableScrollLock: true
                    }}
                    onChange={(e) => {
                      handleStringFieldChange(
                        index,
                        'documentType',
                        e.target.value
                      );
                    }}
                    onBlur={(e) => {
                      setTouched((prev) => ({
                        ...prev,
                        [index]: { ...prev[index], documentType: true },
                      }));
                      validateField(index, 'documentType', e.target.value);
                    }}
                    disabled={isWorkflowEdit && !isFieldEnabled("documentType", modifiable)}
                  >
                    {documentType.map(type => (
                      <MenuItem key={type.value} value={type.value}>
                        {type.label}
                      </MenuItem>
                    ))}
                  </Select>
                  {touched[index]?.documentType && errors[index]?.documentType && (
                    <FormHelperText>{errors[index].documentType}</FormHelperText>
                  )}
                </FormControl>
              </div>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <FormControl
                  fullWidth
                  error={!!touched[index]?.documentTags && !!errors[index]?.documentTags}
                >
                  <Select
                    name="documentTags"
                    value={row.documentTags}
                    MenuProps={{
                      disableScrollLock: true
                    }}
                    onChange={(e) => {
                      handleTagsFieldChange(index, e.target.value as string[]);
                    }}
                    onBlur={(e) => {
                      setTouched((prev) => ({
                        ...prev,
                        [index]: { ...prev[index], documentTags: true },
                      }));
                      validateField(index, 'documentTags', e.target.value);
                    }}
                    multiple
                    renderValue={(selected) => (
                      <div className={styles.chipContainer}>
                        {(selected as string[]).map((value) => {
                          const label = documentTag.find((tag) => tag.value === value)?.label || value;
                          return (
                            <div key={value} className={styles.chip}>
                              {label}
                            </div>
                          );
                        })}
                      </div>
                    )}
                    disabled={isWorkflowEdit && !isFieldEnabled("documentTags", modifiable)}
                  >
                    {documentTag.map(tag => (
                      <MenuItem key={tag.value} value={tag.value}>
                        {tag.label}
                      </MenuItem>
                    ))}
                  </Select>
                  {touched[index]?.documentTags && errors[index]?.documentTags && (
                    <FormHelperText>{errors[index].documentTags}</FormHelperText>
                  )}
                </FormControl>
              </div>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <div className={styles.documentInputRow} style={{flexDirection: "column", gap: "0px"}}>
                  <div className={styles.uploadSection}>
                    <label htmlFor={`documentName-${index}`} className={styles.uploadBox}>
                      <img src={Images.UPLOAD} alt="Upload" width="20" />
                      <input
                        id={`documentName-${index}`}
                        type="file"
                        name="documentName"
                        className={styles.hiddenInput}
                        onClick={(e) => {
                          const input = e.target as HTMLInputElement;
                          if (!rows[index]?.documentName) input.value = '';
                          setTimeout(() => {
                            const file = input.files?.[0] || null;
                            setTouched((prev) => ({
                              ...prev,
                              [index]: { ...prev[index], documentName: true },
                            }));
                            handleFileFieldChange(index, file);
                            validateField(index, 'documentName', file);
                          }, 500);
                        }}
                        onChange={(e) => {
                          const file = e.target.files?.[0] || null;
                          setTouched((prev) => ({
                            ...prev,
                            [index]: { ...prev[index], documentName: true },
                          }));
                          handleFileFieldChange(index, file);
                          validateField(index, 'documentName', file);
                        }}
                        disabled={isWorkflowEdit && !isFieldEnabled("documentName", modifiable)}
                      />
                    </label>
                    <span className={styles.fileName}>
                      {row.documentName?.name || 'No file selected'}
                    </span>
                  </div>
                  {touched[index]?.documentName && errors[index]?.documentName && (
                    <FormHelperText error style={{ marginLeft: '2px', marginTop: '4px' }}>
                      {errors[index].documentName}
                    </FormHelperText>
                  )}
                </div>
              </div>
              <div className={styles.fieldShortList}>
                <ul>
                  <li>
                    <Button className={styles.actionButton}>
                      <img src={Images.DOWNLOAD_BLACK} alt="Download" width="20" />
                    </Button>
                  </li>
                  <li>
                    <Button className={styles.actionButton}>
                      <img src={Images.PRINT_BLACK} alt="Print" width="20" />
                    </Button>
                  </li>
                  <li>
                    <Button
                      className={styles.actionButton}
                      disableRipple
                      disableElevation
                      onClick={() => handleRemoveRow(index)}
                    >
                      <img src={Images.DELETE} alt="Delete" width="20" />
                    </Button>
                  </li>
                </ul>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Documents;
