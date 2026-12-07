import React, { useEffect, useMemo, useState } from "react";
import { Button, Chip, CircularProgress, IconButton } from "@mui/material";
import { ArrowBack as ArrowBackIcon } from "@mui/icons-material";
import { useNavigate, useParams } from "react-router-dom";

import formStyles from "../AssetManagement/AssetCreate/AssetCreate.module.scss";
import { useGetAssetTagTemplateQuery } from "@/store/api/assetApi";
import DesignerCanvas, { CanvasElement } from "./DesignerCanvas";
import { apiElementsToCanvasElements, loadImagePreviews } from "./elementMapping";

const UNIT_LABELS: Record<string, string> = {
  mm: "mm",
  inch: "in",
};

const TEXT_ALIGN_LABELS: Record<string, string> = {
  left: "Left",
  center: "Center",
  right: "Right",
};

const DetailField: React.FC<{ label: string; value?: React.ReactNode }> = ({ label, value }) => (
  <div className={formStyles.formFields}>
    <label>{label}</label>
    <div style={{ padding: "8px 0", fontSize: "0.9rem", color: "#333" }}>
      {value ?? <span style={{ color: "#bbb" }}>—</span>}
    </div>
  </div>
);

const ColorSwatch: React.FC<{ color: string }> = ({ color }) => (
  <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
    <span
      style={{
        display: "inline-block",
        width: 18,
        height: 18,
        borderRadius: 3,
        background: color,
        border: "1px solid #ccc",
        verticalAlign: "middle",
        flexShrink: 0,
      }}
    />
    <span>{color}</span>
  </span>
);

const YesNoChip: React.FC<{ value: boolean; onLabel?: string; offLabel?: string }> = ({
  value,
  onLabel = "Yes",
  offLabel = "No",
}) => (
  <Chip
    label={value ? onLabel : offLabel}
    color={value ? "primary" : "default"}
    size="small"
  />
);

/* ── canvas preview wrapper ────────────────────────────────────────────────── */

// TypeScript allows fewer-parameter functions for callbacks — safe to use as no-ops
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const noop = (..._args: any[]) => {};

const AssetTagTemplateDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  const { data: template, isLoading, isError } = useGetAssetTagTemplateQuery(id!, { skip: !id });

  // Reconstruct canvas elements from API data (shared with the designer)
  const baseElements = useMemo<CanvasElement[]>(() => {
    if (!template) return [];
    const rawElements = Array.isArray(template.elements) ? template.elements : [];
    return apiElementsToCanvasElements(rawElements, Number(template.label_height) || 40);
  }, [template]);

  // Image bytes live behind an authenticated endpoint — fetched separately
  // and overlaid once ready, same as the designer.
  const [imagePreviews, setImagePreviews] = useState<Map<string, string>>(new Map());
  useEffect(() => {
    let cancelled = false;
    loadImagePreviews(baseElements).then((previews) => {
      if (!cancelled) setImagePreviews(previews);
    });
    return () => {
      cancelled = true;
    };
  }, [baseElements]);

  const elements = useMemo(
    () => baseElements.map((el) => (imagePreviews.has(el.id) ? { ...el, imageData: imagePreviews.get(el.id) } : el)),
    [baseElements, imagePreviews]
  );

  // Raw (API-space) elements, grouped by type, for the read-only detail fields below.
  const rawElements = Array.isArray(template?.elements) ? template!.elements : [];
  const barcodeElements = rawElements.filter((e) => e.element_type === "barcode");
  const qrElements = rawElements.filter((e) => e.element_type === "qrcode");
  const textElements = rawElements.filter((e) => e.element_type === "text");
  const imageElements = rawElements.filter((e) => e.element_type === "image");

  if (isLoading) {
    return (
      <div className="appWrapper" style={{ textAlign: "center", paddingTop: 64 }}>
        <CircularProgress />
      </div>
    );
  }

  if (isError || !template) {
    return (
      <div className="appWrapper" style={{ paddingTop: 32 }}>
        <p style={{ color: "red" }}>Failed to load template details.</p>
        <Button variant="outlined" onClick={() => navigate("/asset-tag-template")}>
          Back to List
        </Button>
      </div>
    );
  }

  const unit = UNIT_LABELS[template.unit] ?? template.unit;
  const printer = template.printer_settings || ({} as typeof template.printer_settings);
  const templateTypeLabel = template.template_type_display ?? "—";

  return (
    <div className={`appWrapper ${formStyles.addAssetContainer}`}>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <IconButton size="small" onClick={() => navigate("/asset-tag-template")} title="Back to list">
          <ArrowBackIcon fontSize="small" />
        </IconButton>
        <h3 className="pageTitle" style={{ margin: 0 }}>Template Details</h3>
      </div>

      <div className={formStyles.singlePageForm}>
        <div className={formStyles.formContent}>

          {/* ── Canvas Preview ──────────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>Label Preview</h4>
            <div
              style={{
                display: "flex",
                justifyContent: "center",
                alignItems: "center",
                padding: "16px 0",
                background: "#c8cdd4",
                borderRadius: 4,
                minHeight: 200,
              }}
            >
              {/* pointer-events: none makes the canvas fully read-only */}
              <div style={{ pointerEvents: "none", userSelect: "none" }}>
                <DesignerCanvas
                  elements={elements}
                  selectedId={null}
                  onSelect={noop}
                  onMove={noop}
                  onResize={noop}
                  onDrop={noop}
                  onDelete={noop}
                  labelWidth={template.label_width}
                  labelHeight={template.label_height}
                  backgroundColor={template.background_color}
                />
              </div>
            </div>
            <div style={{ textAlign: "center", fontSize: "0.75rem", color: "#888", marginTop: 8 }}>
              {template.label_width} × {template.label_height} {unit}
              &nbsp;·&nbsp;
              {templateTypeLabel}
            </div>
          </div>

          {/* ── General Parameters ──────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>General Parameters</h4>
            <div className={formStyles.formContainer}>
              <DetailField label="Template Name" value={template.name} />
              <DetailField label="Template Type" value={templateTypeLabel} />
              <DetailField label="Description" value={template.description} />
              <DetailField label="Unit Type" value={UNIT_LABELS[template.unit] ?? template.unit} />
              <DetailField label="Orientation" value={template.orientation ?? "—"} />
              <DetailField label={`Label Width (${unit})`} value={template.label_width} />
              <DetailField label={`Label Height (${unit})`} value={template.label_height} />
              <DetailField
                label="Background Color"
                value={template.background_color ? <ColorSwatch color={template.background_color} /> : undefined}
              />
            </div>
          </div>

          {/* ── Barcode Elements ─────────────────────────────────────────────── */}
          {barcodeElements.map((el, i) => (
            <div key={el.id ?? i} className={`${formStyles.AssetStepsContainer} bordered`}>
              <h4 className={formStyles.pageTitle}>
                Barcode Element{barcodeElements.length > 1 ? ` ${i + 1}` : ""}
              </h4>
              <div className={formStyles.formContainer}>
                <DetailField label={`X Position (${unit})`} value={el.x} />
                <DetailField label={`Y Position (${unit})`} value={el.y} />
                <DetailField label={`Width (${unit})`} value={el.width} />
                <DetailField label={`Height (${unit})`} value={el.height} />
              </div>
            </div>
          ))}

          {/* ── QR Code Elements ─────────────────────────────────────────────── */}
          {qrElements.map((el, i) => (
            <div key={el.id ?? i} className={`${formStyles.AssetStepsContainer} bordered`}>
              <h4 className={formStyles.pageTitle}>
                QR Code Element{qrElements.length > 1 ? ` ${i + 1}` : ""}
              </h4>
              <div className={formStyles.formContainer}>
                <DetailField label={`X Position (${unit})`} value={el.x} />
                <DetailField label={`Y Position (${unit})`} value={el.y} />
                <DetailField label={`Width (${unit})`} value={el.width} />
                <DetailField label={`Height (${unit})`} value={el.height} />
              </div>
            </div>
          ))}

          {/* ── Text Elements ─────────────────────────────────────────────────── */}
          {textElements.map((el, i) => (
            <div key={el.id ?? i} className={`${formStyles.AssetStepsContainer} bordered`}>
              <h4 className={formStyles.pageTitle}>
                Text Element{textElements.length > 1 ? ` ${i + 1}` : ""}
              </h4>
              <div className={formStyles.formContainer}>
                <DetailField
                  label="Text Template"
                  value={<span style={{ fontFamily: "monospace", fontSize: "0.85rem" }}>{el.config?.content}</span>}
                />
                <DetailField label={`X Position (${unit})`} value={el.x} />
                <DetailField label={`Y Position (${unit})`} value={el.y} />
                <DetailField label="Font Name" value={el.config?.font_name} />
                <DetailField label="Font Size (pt)" value={el.config?.font_size} />
                <DetailField
                  label="Text Alignment"
                  value={el.config?.align ? (TEXT_ALIGN_LABELS[el.config.align] ?? el.config.align) : undefined}
                />
                <DetailField
                  label="Text Color"
                  value={el.config?.color ? <ColorSwatch color={el.config.color} /> : undefined}
                />
              </div>
            </div>
          ))}

          {/* ── Image Elements ───────────────────────────────────────────────── */}
          {imageElements.map((el, i) => (
            <div key={el.id ?? i} className={`${formStyles.AssetStepsContainer} bordered`}>
              <h4 className={formStyles.pageTitle}>
                Image Element{imageElements.length > 1 ? ` ${i + 1}` : ""}
              </h4>
              <div className={formStyles.formContainer}>
                <DetailField label={`X Position (${unit})`} value={el.x} />
                <DetailField label={`Y Position (${unit})`} value={el.y} />
                <DetailField label={`Width (${unit})`} value={el.width} />
                <DetailField label={`Height (${unit})`} value={el.height} />
                <DetailField label="Fit" value={el.config?.object_fit} />
              </div>
            </div>
          ))}

          {/* ── Sheet Configuration ─────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>Sheet Configuration</h4>
            <div className={formStyles.formContainer}>
              <DetailField label={`Sheet Label Row Gap (${unit})`} value={template.sheet_label_height} />
              <DetailField label="Labels per Row" value={template.labels_per_row} />
              <DetailField label="Sheet Labels Count" value={template.sheet_labels_count} />
              <DetailField label={`Margin Top (${unit})`} value={template.margin_top} />
              <DetailField label={`Margin Bottom (${unit})`} value={template.margin_bottom} />
              <DetailField label={`Margin Left (${unit})`} value={template.margin_left} />
              <DetailField label={`Margin Right (${unit})`} value={template.margin_right} />
              <DetailField label={`Labels Horizontal Gap (${unit})`} value={template.labels_horizontal_gap} />
            </div>
          </div>

          {/* ── Printer Properties ──────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>Printer Properties</h4>
            <div className={formStyles.formContainer}>
              <DetailField label="Batch Cut" value={printer.batch_cut} />
              <DetailField label="Print Speed" value={printer.print_speed} />
              <DetailField label="Cut After Printing" value={<YesNoChip value={Boolean(printer.cut_after_printing)} />} />
              <DetailField label="Print Mirror" value={<YesNoChip value={Boolean(printer.print_mirror)} />} />
              <DetailField label="Is Continuous" value={<YesNoChip value={Boolean(printer.is_continuous)} />} />
            </div>
          </div>

          {/* ── Media / Calibration ─────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>Media / Calibration</h4>
            <div className={formStyles.formContainer}>
              <DetailField label={`Gap Length (${unit})`} value={printer.gap_length} />
              <DetailField label={`Mark Length (${unit})`} value={printer.mark_length} />
              <DetailField label={`Offset Length (${unit})`} value={printer.offset_length} />
            </div>
          </div>

          {/* ── Status ──────────────────────────────────────────────────────── */}
          <div className={`${formStyles.AssetStepsContainer} bordered`}>
            <h4 className={formStyles.pageTitle}>Status</h4>
            <div className={formStyles.formContainer}>
              <DetailField label="Default Template" value={<YesNoChip value={template.is_default} />} />
              <DetailField
                label="Active"
                value={
                  <Chip
                    label={template.is_active ? "Active" : "Inactive"}
                    color={template.is_active ? "success" : "default"}
                    size="small"
                  />
                }
              />
            </div>
          </div>

        </div>

        <div className={formStyles.stickyFooter}>
          <Button variant="outlined" onClick={() => navigate("/asset-tag-template")}>
            Back
          </Button>
          <Button
            variant="contained"
            onClick={() => navigate(`/asset-tag-template/${id}/edit`)}
          >
            Edit
          </Button>
        </div>
      </div>
    </div>
  );
};

export default AssetTagTemplateDetail;
