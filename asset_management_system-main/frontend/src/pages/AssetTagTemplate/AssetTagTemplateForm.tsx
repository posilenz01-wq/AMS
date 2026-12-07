import React, { useEffect } from "react";
import {
  TextField,
  MenuItem,
  Switch,
  FormControlLabel,
  Button,
  CircularProgress,
} from "@mui/material";
import { useNavigate, useParams } from "react-router-dom";
import { useForm, Controller } from "react-hook-form";

import styles from "../AssetManagement/AssetCreate/AssetCreate.module.scss";
import { useToast } from "@/components/common/Toast/ToastProvider";

import {
  useCreateAssetTagTemplateMutation,
  useGetAssetTagTemplateQuery,
  useUpdateAssetTagTemplateMutation,
} from "@/store/api/assetApi";

import StickerPreview from "./StickerPreview";

const templateTypes = [
  { value: "barcode", label: "Barcode" },
  { value: "qrcode", label: "QR Code" },
  { value: "both", label: "Barcode + QR" },
];

const orientationOptions = [
  { value: "portrait", label: "Portrait" },
  { value: "landscape", label: "Landscape" },
];

const textAlignOptions = [
  { value: "left", label: "Left" },
  { value: "center", label: "Center" },
  { value: "right", label: "Right" },
];

const unitOptions = [
  { value: "mm", label: "Millimeter (mm)" },
  { value: "inch", label: "Inch" },
];

const AssetTagTemplateForm = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = Boolean(id);
  const { showToast } = useToast();

  const { data } = useGetAssetTagTemplateQuery(id!, { skip: !id });

  const [createTemplate, { isLoading: isCreating }] =
    useCreateAssetTagTemplateMutation();
  const [updateTemplate, { isLoading: isUpdating }] =
    useUpdateAssetTagTemplateMutation();

  const isLoading = isCreating || isUpdating;

  const { control, handleSubmit, reset, watch } = useForm({
    defaultValues: {
      name: "",
      template_type: "barcode",
      description: "",
      unit: "mm",
      orientation: "portrait",
      label_width: 50,
      label_height: 25,
      barcode_x: 5,
      barcode_y: 7,
      barcode_width: 40,
      barcode_height: 10,
      qr_x: 16,
      qr_y: 6,
      qr_width: 18,
      qr_height: 18,
      text: "{asset_tag}",
      text_x: 25,
      text_y: 2,
      font_name: "Helvetica",
      font_size: 8,
      text_align: "center",
      text_color: "#000000",
      background_color: "#ffffff",
      sheet_label_height: 0,
      labels_per_row: 1,
      sheet_labels_count: 1,
      margin_top: 2,
      margin_bottom: 2,
      margin_left: 2,
      margin_right: 2,
      labels_horizontal_gap: 0,
      batch_cut: 0,
      cut_after_printing: false,
      print_speed: 0,
      print_mirror: false,
      is_continuous: false,
      gap_length: 0,
      mark_length: 0,
      offset_length: 0,
      is_default: false,
      is_active: true,
    },
  });

  const watchedValues = watch();

  useEffect(() => {
    if (data) reset(data);
  }, [data, reset]);

  const onSubmit = async (values: any) => {
    try {
      if (isEdit) {
        await updateTemplate({ id: id!, body: values }).unwrap();
        showToast("Template updated successfully", "success");
      } else {
        await createTemplate(values).unwrap();
        showToast("Template created successfully", "success");
      }
      navigate("/asset-tag-template");
    } catch {
      showToast("Failed to save template", "error");
    }
  };

  return (
    <div className={`appWrapper ${styles.addAssetContainer}`}>
      <h3 className="pageTitle">
        {isEdit ? "Edit Template" : "Create Template"}
      </h3>

      <form onSubmit={handleSubmit(onSubmit)}>
        <div className={styles.singlePageForm}>
          <div className={styles.formContent}>

            {/* Preview */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Preview</h4>
              <div className={styles.formContainer}>
                <StickerPreview values={watchedValues} />
              </div>
            </div>

            {/* General Information */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>General Information</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Template Name</label>
                  <Controller
                    name="name"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Template Type</label>
                  <Controller
                    name="template_type"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth select variant="outlined" {...field}>
                        {templateTypes.map((item) => (
                          <MenuItem key={item.value} value={item.value}>
                            {item.label}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </div>

                <div className={`${styles.formFields} ${styles.fullWidth}`}>
                  <label>Description</label>
                  <Controller
                    name="description"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        fullWidth
                        variant="outlined"
                        multiline
                        rows={3}
                        placeholder="Enter template description"
                        {...field}
                      />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Unit</label>
                  <Controller
                    name="unit"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth select variant="outlined" {...field}>
                        {unitOptions.map((item) => (
                          <MenuItem key={item.value} value={item.value}>
                            {item.label}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Orientation</label>
                  <Controller
                    name="orientation"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth select variant="outlined" {...field}>
                        {orientationOptions.map((item) => (
                          <MenuItem key={item.value} value={item.value}>
                            {item.label}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Label Size */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Label Size</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Label Width (mm)</label>
                  <Controller
                    name="label_width"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Label Height (mm)</label>
                  <Controller
                    name="label_height"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Barcode Settings */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Barcode Settings</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Barcode X (mm)</label>
                  <Controller
                    name="barcode_x"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Barcode Y (mm)</label>
                  <Controller
                    name="barcode_y"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Barcode Width (mm)</label>
                  <Controller
                    name="barcode_width"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Barcode Height (mm)</label>
                  <Controller
                    name="barcode_height"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* QR Code Settings */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>QR Code Settings</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>QR X (mm)</label>
                  <Controller
                    name="qr_x"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>QR Y (mm)</label>
                  <Controller
                    name="qr_y"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>QR Width (mm)</label>
                  <Controller
                    name="qr_width"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>QR Height (mm)</label>
                  <Controller
                    name="qr_height"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Text Settings */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Text Settings</h4>
              <div className={styles.formContainer}>

                <div className={`${styles.formFields} ${styles.fullWidth}`}>
                  <label>Text Template</label>
                  <Controller
                    name="text"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        fullWidth
                        variant="outlined"
                        helperText="Placeholders: {asset_tag} | {asset_name} | {serial_number} | {category}"
                        {...field}
                      />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Text X (mm)</label>
                  <Controller
                    name="text_x"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Text Y (mm)</label>
                  <Controller
                    name="text_y"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Font Name</label>
                  <Controller
                    name="font_name"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Font Size</label>
                  <Controller
                    name="font_size"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Text Alignment</label>
                  <Controller
                    name="text_align"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth select variant="outlined" {...field}>
                        {textAlignOptions.map((item) => (
                          <MenuItem key={item.value} value={item.value}>
                            {item.label}
                          </MenuItem>
                        ))}
                      </TextField>
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Text Color</label>
                  <Controller
                    name="text_color"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="color" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Sticker Appearance */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Sticker Appearance</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Background Color</label>
                  <Controller
                    name="background_color"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="color" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Sheet Configuration */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Sheet Configuration</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Sheet Label Row Gap (mm)</label>
                  <Controller
                    name="sheet_label_height"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Labels per Row</label>
                  <Controller
                    name="labels_per_row"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Sheet Labels Count</label>
                  <Controller
                    name="sheet_labels_count"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Margin Top (mm)</label>
                  <Controller
                    name="margin_top"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Margin Bottom (mm)</label>
                  <Controller
                    name="margin_bottom"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Margin Left (mm)</label>
                  <Controller
                    name="margin_left"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Margin Right (mm)</label>
                  <Controller
                    name="margin_right"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Labels Horizontal Gap (mm)</label>
                  <Controller
                    name="labels_horizontal_gap"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Printer Properties */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Printer Properties</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Batch Cut</label>
                  <Controller
                    name="batch_cut"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Print Speed</label>
                  <Controller
                    name="print_speed"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <Controller
                    name="cut_after_printing"
                    control={control}
                    render={({ field }) => (
                      <FormControlLabel
                        control={
                          <Switch
                            checked={field.value}
                            onChange={field.onChange}
                          />
                        }
                        label="Cut After Printing"
                      />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <Controller
                    name="print_mirror"
                    control={control}
                    render={({ field }) => (
                      <FormControlLabel
                        control={
                          <Switch
                            checked={field.value}
                            onChange={field.onChange}
                          />
                        }
                        label="Print Mirror"
                      />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <Controller
                    name="is_continuous"
                    control={control}
                    render={({ field }) => (
                      <FormControlLabel
                        control={
                          <Switch
                            checked={field.value}
                            onChange={field.onChange}
                          />
                        }
                        label="Is Continuous"
                      />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Media / Calibration */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Media / Calibration</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <label>Gap Length (mm)</label>
                  <Controller
                    name="gap_length"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Mark Length (mm)</label>
                  <Controller
                    name="mark_length"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <label>Offset Length (mm)</label>
                  <Controller
                    name="offset_length"
                    control={control}
                    render={({ field }) => (
                      <TextField fullWidth type="number" variant="outlined" {...field} />
                    )}
                  />
                </div>

              </div>
            </div>

            {/* Status */}
            <div className={`${styles.AssetStepsContainer} bordered`}>
              <h4 className={styles.pageTitle}>Status</h4>
              <div className={styles.formContainer}>

                <div className={styles.formFields}>
                  <Controller
                    name="is_default"
                    control={control}
                    render={({ field }) => (
                      <FormControlLabel
                        control={
                          <Switch
                            checked={field.value}
                            onChange={field.onChange}
                          />
                        }
                        label="Default Template"
                      />
                    )}
                  />
                </div>

                <div className={styles.formFields}>
                  <Controller
                    name="is_active"
                    control={control}
                    render={({ field }) => (
                      <FormControlLabel
                        control={
                          <Switch
                            checked={field.value}
                            onChange={field.onChange}
                          />
                        }
                        label="Active"
                      />
                    )}
                  />
                </div>

              </div>
            </div>

          </div>

          <div className={styles.stickyFooter}>
            <Button
              variant="outlined"
              onClick={() => navigate("/asset-tag-template")}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={isLoading}
            >
              {isLoading ? (
                <CircularProgress size={24} />
              ) : isEdit ? (
                "Update Template"
              ) : (
                "Save Template"
              )}
            </Button>
          </div>

        </div>
      </form>
    </div>
  );
};

export default AssetTagTemplateForm;
