import React, { useCallback, useEffect, useRef, useState } from "react";
import { Button, CircularProgress, IconButton, Tooltip } from "@mui/material";
import {
  ArrowBack as ArrowBackIcon,
  Save as SaveIcon,
  Undo as UndoIcon,
  Redo as RedoIcon,
  QrCode2 as QrCodeIcon,
  TextFields as TextIcon,
  Image as ImageIcon,
  ZoomIn as ZoomInIcon,
  ZoomOut as ZoomOutIcon,
  Delete as DeleteIcon,
  ContentCopy as CopyIcon,
  FormatAlignLeft,
  FormatAlignCenter,
  FormatAlignRight,
} from "@mui/icons-material";
import { useNavigate, useParams } from "react-router-dom";

import {
  useCreateAssetTagTemplateMutation,
  useGetAssetTagTemplateQuery,
  useUpdateAssetTagTemplateMutation,
} from "@/store/api/assetApi";
import { useToast } from "@/components/common/Toast/ToastProvider";

import DesignerCanvas, { CanvasElement, ElementType, BARCODE_BARS, QR_MATRIX, QR_SIZE, resolvePreviewText } from "./DesignerCanvas";
import { apiElementsToCanvasElements, isFreshImageUpload, loadImagePreviews } from "./elementMapping";
import styles from "./AssetTagTemplateDesigner.module.scss";

/* ─────────────────────────────────────────────────────────────────── */
/*  Barcode SVG icon (not in MUI, so we inline it)                    */
/* ─────────────────────────────────────────────────────────────────── */
const BarcodeIcon: React.FC = () => (
  <svg viewBox="0 0 24 24" fill="currentColor">
    <path d="M2 4h2v16H2zm3 0h1v16H5zm2 0h2v16H7zm3 0h1v16h-1zm2 0h1v16h-1zm2 0h2v16h-2zm3 0h1v16h-1zm2 0h1v16h-1z" />
  </svg>
);

/* ─────────────────────────────────────────────────────────────────── */
/*  Constants                                                          */
/* ─────────────────────────────────────────────────────────────────── */
const DEFAULT_SIZES: Record<ElementType, { width: number; height: number }> = {
  barcode: { width: 40, height: 12 },
  qrcode: { width: 18, height: 18 },
  text: { width: 40, height: 8 },
  image: { width: 20, height: 15 },
};

// Every type but text is capped at one instance on the canvas.
const canAddType = (type: ElementType, elements: CanvasElement[]) =>
  type === "text" || !elements.some((e) => e.type === type);

const FONT_OPTIONS = [
  "Helvetica", "Arial", "Times New Roman", "Courier", "Georgia", "Verdana",
];

const PLACEHOLDER_CHIPS = [
  { label: "Asset Tag", token: "{asset_tag}" },
  { label: "Asset Name", token: "{asset_name}" },
  { label: "Category", token: "{category}" },
];

function parseTextTokens(text: string): string[] {
  return text.split(/\s*\|\s*/).map((s) => s.trim()).filter(Boolean);
}

const uid = () => crypto.randomUUID();

/* ─────────────────────────────────────────────────────────────────── */
/*  State types                                                        */
/* ─────────────────────────────────────────────────────────────────── */
interface TemplateConfig {
  name: string;
  description: string;
  unit: string;
  orientation: string;
  labelWidth: number;
  labelHeight: number;
  backgroundColor: string;
  // Sheet
  sheetLabelHeight: number;
  labelsPerRow: number;
  sheetLabelsCount: number;
  marginTop: number;
  marginBottom: number;
  marginLeft: number;
  marginRight: number;
  labelsHorizontalGap: number;
  // Printer (ThermalLabel)
  batchCut: number;
  cutAfterPrinting: boolean;
  printSpeed: number;
  printMirror: boolean;
  isContinuous: boolean;
  darkness: number;
  // Media
  gapLength: number;
  markLength: number;
  offsetLength: number;
  // Status
  isDefault: boolean;
  isActive: boolean;
}

const DEFAULT_CONFIG: TemplateConfig = {
  name: "",
  description: "",
  unit: "mm",
  orientation: "portrait",
  labelWidth: 80,
  labelHeight: 40,
  backgroundColor: "#ffffff",
  sheetLabelHeight: 0,
  labelsPerRow: 1,
  sheetLabelsCount: 1,
  marginTop: 2,
  marginBottom: 2,
  marginLeft: 2,
  marginRight: 2,
  labelsHorizontalGap: 0,
  batchCut: 0,
  cutAfterPrinting: false,
  printSpeed: 4,
  printMirror: false,
  isContinuous: false,
  darkness: 0,
  gapLength: 0,
  markLength: 0,
  offsetLength: 0,
  isDefault: false,
  isActive: true,
};

/* ─────────────────────────────────────────────────────────────────── */
/*  API conversion helpers                                             */
/* ─────────────────────────────────────────────────────────────────── */
function apiToElements(data: any): CanvasElement[] {
  const rawElements: any[] = Array.isArray(data.elements) ? data.elements : [];
  return apiElementsToCanvasElements(rawElements, Number(data.label_height) || 40);
}

function apiToConfig(data: any): TemplateConfig {
  const printer = data.printer_settings || {};
  return {
    name: data.name || "",
    description: data.description || "",
    unit: data.unit || "mm",
    orientation: data.orientation || "portrait",
    labelWidth: Number(data.label_width) || 80,
    labelHeight: Number(data.label_height) || 40,
    backgroundColor: data.background_color || "#ffffff",
    sheetLabelHeight: Number(data.sheet_label_height) || 0,
    labelsPerRow: Number(data.labels_per_row) || 1,
    sheetLabelsCount: Number(data.sheet_labels_count) || 1,
    marginTop: Number(data.margin_top) || 2,
    marginBottom: Number(data.margin_bottom) || 2,
    marginLeft: Number(data.margin_left) || 2,
    marginRight: Number(data.margin_right) || 2,
    labelsHorizontalGap: Number(data.labels_horizontal_gap) || 0,
    batchCut: Number(printer.batch_cut) || 0,
    cutAfterPrinting: Boolean(printer.cut_after_printing),
    printSpeed: Number(printer.print_speed) || 4,
    printMirror: Boolean(printer.print_mirror),
    isContinuous: Boolean(printer.is_continuous),
    darkness: Number(data.darkness) || 0,
    gapLength: Number(printer.gap_length) || 0,
    markLength: Number(printer.mark_length) || 0,
    offsetLength: Number(printer.offset_length) || 0,
    isDefault: Boolean(data.is_default),
    isActive: data.is_active !== undefined ? Boolean(data.is_active) : true,
  };
}

function buildPayload(config: TemplateConfig, elements: CanvasElement[]) {
  const lh = config.labelHeight;
  const toApiY = (el: CanvasElement) => Math.max(0, lh - el.y - el.height);

  const apiElements = elements.map((el, index) => {
    const shared = {
      id: el.id,
      element_type: el.type,
      x: +el.x.toFixed(2),
      y: +toApiY(el).toFixed(2),
      width: +el.width.toFixed(2),
      height: +el.height.toFixed(2),
      z_index: index,
    };

    if (el.type === "text") {
      return {
        ...shared,
        config: {
          content: el.text ?? "{asset_tag}",
          font_name: el.fontName ?? "Helvetica",
          font_size: el.fontSize ?? 8,
          align: el.textAlign ?? "center",
          color: el.textColor ?? "#000000",
          bold: el.bold ?? false,
          italic: el.italic ?? false,
        },
      };
    }

    if (el.type === "image") {
      return {
        ...shared,
        config: { object_fit: el.imageObjectFit ?? "contain" },
        // Fresh upload → the actual file goes as multipart form data (see
        // buildFormData); the backend fills in image_document from it, so we
        // omit the key here. Existing, unchanged → keep its id. Removed →
        // send null to clear it.
        ...(isFreshImageUpload(el)
          ? {}
          : el.imageDocumentId
            ? { image_document: el.imageDocumentId }
            : { image_document: null }),
      };
    }

    return { ...shared, config: {} };
  });

  return {
    name: config.name,
    description: config.description,
    unit: config.unit,
    orientation: config.orientation,
    label_width: config.labelWidth,
    label_height: lh,
    background_color: config.backgroundColor,
    elements: apiElements,
    sheet_label_height: config.sheetLabelHeight,
    labels_per_row: config.labelsPerRow,
    sheet_labels_count: config.sheetLabelsCount,
    margin_top: config.marginTop,
    margin_bottom: config.marginBottom,
    margin_left: config.marginLeft,
    margin_right: config.marginRight,
    labels_horizontal_gap: config.labelsHorizontalGap,
    printer_settings: {
      batch_cut: config.batchCut,
      cut_after_printing: config.cutAfterPrinting,
      print_speed: config.printSpeed,
      print_mirror: config.printMirror,
      is_continuous: config.isContinuous,
      gap_length: config.gapLength,
      mark_length: config.markLength,
      offset_length: config.offsetLength,
    },
    is_default: config.isDefault,
    is_active: config.isActive,
  };
}

function dataUriToBlob(dataUri: string): Blob {
  const commaIndex = dataUri.indexOf(",");
  const header = dataUri.slice(0, commaIndex);
  const mime = header.match(/data:(.*?);base64/)?.[1] || "application/octet-stream";
  const binary = atob(dataUri.slice(commaIndex + 1));
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return new Blob([bytes], { type: mime });
}

/**
 * Send as multipart/form-data: "elements" and "printer_settings" go over as
 * JSON strings (parsed server-side by convert_level1_payload_to_json), and
 * a freshly-uploaded image element's bytes go as a real file under "image" —
 * FileUploadMiddleware turns it into a Document before the view runs.
 */
function buildFormData(payload: ReturnType<typeof buildPayload>, elements: CanvasElement[]): FormData {
  const formData = new FormData();

  Object.entries(payload).forEach(([key, value]) => {
    if (key === "elements" || key === "printer_settings") {
      formData.append(key, JSON.stringify(value));
    } else {
      formData.append(key, String(value));
    }
  });

  const freshImage = elements.find((el) => el.type === "image" && isFreshImageUpload(el));
  if (freshImage?.imageData) {
    formData.append("image", dataUriToBlob(freshImage.imageData), "image.png");
  }

  return formData;
}

/* ─────────────────────────────────────────────────────────────────── */
/*  Small reusable property row components                            */
/* ─────────────────────────────────────────────────────────────────── */
const PropRow: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className={styles.propRow}>
    <span className={styles.propLabel}>{label}</span>
    <div className={styles.propValue}>{children}</div>
  </div>
);

const PropNum: React.FC<{
  label: string; value: number; onChange: (v: number) => void; min?: number; step?: number;
}> = ({ label, value, onChange, min = 0, step = 1 }) => (
  <PropRow label={label}>
    <input
      type="number"
      className={styles.propInput}
      value={value}
      min={min}
      step={step}
      onChange={(e) => onChange(Number(e.target.value))}
    />
  </PropRow>
);

const PropCheck: React.FC<{
  label: string; value: boolean; onChange: (v: boolean) => void;
}> = ({ label, value, onChange }) => (
  <PropRow label={label}>
    <input
      type="checkbox"
      className={styles.propCheckbox}
      checked={value}
      onChange={(e) => onChange(e.target.checked)}
    />
  </PropRow>
);

const PropSelect: React.FC<{
  label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[];
}> = ({ label, value, onChange, options }) => (
  <PropRow label={label}>
    <select
      className={styles.propSelect}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    >
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  </PropRow>
);

/* ─────────────────────────────────────────────────────────────────── */
/*  Image upload control                                              */
/* ─────────────────────────────────────────────────────────────────── */
interface ImageUploadControlsProps {
  imageData?: string;
  imageObjectFit: "contain" | "cover" | "fill";
  onChange: (patch: { imageData?: string; imageDocumentId?: string; imageObjectFit?: "contain" | "cover" | "fill" }) => void;
}

const FIT_OPTIONS = [
  { value: "contain", label: "Contain (letterbox)" },
  { value: "cover", label: "Cover (crop to fill)" },
  { value: "fill", label: "Fill (stretch)" },
];

const ImageUploadControls: React.FC<ImageUploadControlsProps> = ({ imageData, imageObjectFit, onChange }) => {
  const fileRef = React.useRef<HTMLInputElement>(null);

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const data = ev.target?.result as string;
      // Replacing the file drops the old Document reference — buildFormData
      // uploads this new one and the backend assigns a fresh id.
      onChange({ imageData: data, imageDocumentId: undefined });
    };
    reader.readAsDataURL(file);
    // Reset so the same file can be re-selected
    e.target.value = "";
  };

  return (
    <>
      {/* Preview */}
      {imageData && (
        <div className={styles.propRow} style={{ justifyContent: "center", padding: "8px 12px" }}>
          <img
            src={imageData}
            alt="preview"
            style={{
              maxWidth: "100%",
              maxHeight: 80,
              objectFit: "contain",
              border: "1px solid #e0e4eb",
              borderRadius: 4,
            }}
          />
        </div>
      )}

      {/* Upload button */}
      <div className={styles.propRow}>
        <div className={styles.propValue} style={{ flex: 1 }}>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            style={{ display: "none" }}
            onChange={handleFile}
          />
          <button
            className={styles.propInput}
            style={{ cursor: "pointer", textAlign: "left", height: 28, background: "#f5f7fa" }}
            onClick={() => fileRef.current?.click()}
          >
            {imageData ? "Change Image…" : "Upload Image…"}
          </button>
        </div>
      </div>

      {/* Clear */}
      {imageData && (
        <div className={styles.propRow}>
          <div className={styles.propValue}>
            <button
              className={styles.propInput}
              style={{ cursor: "pointer", color: "#d32f2f", background: "#fff5f5", height: 26, textAlign: "left" }}
              onClick={() => onChange({ imageData: undefined, imageDocumentId: undefined })}
            >
              Remove Image
            </button>
          </div>
        </div>
      )}

      {/* Fit mode */}
      <PropRow label="Fit">
        <select
          className={styles.propSelect}
          value={imageObjectFit}
          onChange={(e) => onChange({ imageObjectFit: e.target.value as "contain" | "cover" | "fill" })}
        >
          {FIT_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </PropRow>

      <div style={{ padding: "4px 12px 6px", fontSize: "0.7rem", color: "#999", lineHeight: 1.4 }}>
        Accepted: PNG, JPG, SVG, GIF, WebP
      </div>
    </>
  );
};

/* ─────────────────────────────────────────────────────────────────── */
/*  Right properties panel                                            */
/* ─────────────────────────────────────────────────────────────────── */
interface PropPanelProps {
  config: TemplateConfig;
  selectedElement: CanvasElement | undefined;
  onConfigChange: (p: Partial<TemplateConfig>) => void;
  onElementChange: (id: string, p: Partial<CanvasElement>) => void;
}

const PropertiesPanel: React.FC<PropPanelProps> = ({
  config, selectedElement, onConfigChange, onElementChange,
}) => {
  const cfg = <K extends keyof TemplateConfig>(k: K) =>
    (v: TemplateConfig[K]) => onConfigChange({ [k]: v } as Partial<TemplateConfig>);

  const el = selectedElement;
  const patchEl = (p: Partial<CanvasElement>) => el && onElementChange(el.id, p);

  const [chipDragOver, setChipDragOver] = useState(false);

  return (
    <aside className={styles.propertiesPanel}>
      {/* Template name */}
      <div className={styles.propNameSection}>
        <div className={styles.propNameLabel}>Template Name</div>
        <input
          className={styles.propNameInput}
          placeholder="Enter template name..."
          value={config.name}
          onChange={(e) => onConfigChange({ name: e.target.value })}
        />
      </div>

      <div className={styles.propPanelScroll}>

        {/* ── Selected element properties ── */}
        {el && (
          <>
            <div className={styles.propSection}>
              {el.type.charAt(0).toUpperCase() + el.type.slice(1)} Properties
            </div>
            <PropNum label="X (mm)" value={+el.x.toFixed(2)} onChange={(v) => patchEl({ x: v })} step={0.5} />
            <PropNum label="Y (mm)" value={+el.y.toFixed(2)} onChange={(v) => patchEl({ y: v })} step={0.5} />
            <PropNum label="Width (mm)" value={+el.width.toFixed(2)} onChange={(v) => patchEl({ width: v })} min={2} step={0.5} />
            <PropNum label="Height (mm)" value={+el.height.toFixed(2)} onChange={(v) => patchEl({ height: v })} min={2} step={0.5} />

            {el.type === "text" && (
              <>
                {/* Draggable placeholder chips palette */}
                <div className={styles.chipPaletteRow}>
                  <span className={styles.chipPaletteLabel}>Fields</span>
                  <div className={styles.chipPalette}>
                    {PLACEHOLDER_CHIPS.map((chip) => (
                      <div
                        key={chip.token}
                        className={styles.placeholderChip}
                        draggable
                        onDragStart={(e) => {
                          e.dataTransfer.setData("text/placeholder-token", chip.token);
                          e.dataTransfer.effectAllowed = "copy";
                        }}
                      >
                        {chip.label}
                      </div>
                    ))}
                  </div>
                </div>
                {/* Drop zone — drop chips here to compose text; | inserted automatically */}
                <div
                  className={`${styles.textDropZone} ${chipDragOver ? styles.textDropZoneActive : ""}`}
                  onDragOver={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; setChipDragOver(true); }}
                  onDragLeave={() => setChipDragOver(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setChipDragOver(false);
                    const token = e.dataTransfer.getData("text/placeholder-token");
                    if (!token) return;
                    const tokens = el.text ? parseTextTokens(el.text) : [];
                    tokens.push(token);
                    patchEl({ text: tokens.join(" | ") });
                  }}
                >
                  {el.text
                    ? parseTextTokens(el.text).map((part, i) => {
                        const chip = PLACEHOLDER_CHIPS.find((c) => c.token === part);
                        const label = chip ? chip.label : part;
                        return (
                          <React.Fragment key={i}>
                            {i > 0 && <span className={styles.textSeparatorDivider}>|</span>}
                            <span className={styles.textTokenChip}>
                              {label}
                              <button
                                className={styles.textTokenRemove}
                                onClick={() => {
                                  const tokens = parseTextTokens(el.text ?? "").filter((_, j) => j !== i);
                                  patchEl({ text: tokens.join(" | ") });
                                }}
                              >×</button>
                            </span>
                          </React.Fragment>
                        );
                      })
                    : <span className={styles.textDropHint}>Drag fields here</span>
                  }
                </div>
                <PropSelect
                  label="Font"
                  value={el.fontName ?? "Helvetica"}
                  onChange={(v) => patchEl({ fontName: v })}
                  options={FONT_OPTIONS.map((f) => ({ value: f, label: f }))}
                />
                <PropNum label="Font Size (pt)" value={el.fontSize ?? 8} onChange={(v) => patchEl({ fontSize: v })} min={4} step={0.5} />
                <PropRow label="Style">
                  <div className={styles.formatBtns}>
                    <button className={`${styles.formatBtn} ${el.bold ? styles.formatBtnActive : ""}`} onClick={() => patchEl({ bold: !el.bold })}>B</button>
                    <button className={`${styles.formatBtn} ${el.italic ? styles.formatBtnActive : ""}`} onClick={() => patchEl({ italic: !el.italic })}><em>I</em></button>
                  </div>
                </PropRow>
                <PropRow label="Alignment">
                  <div className={styles.alignBtns}>
                    {(["left", "center", "right"] as const).map((a) => (
                      <button
                        key={a}
                        className={`${styles.alignBtn} ${el.textAlign === a ? styles.alignBtnActive : ""}`}
                        onClick={() => patchEl({ textAlign: a })}
                        title={a}
                      >
                        {a === "left" && <FormatAlignLeft />}
                        {a === "center" && <FormatAlignCenter />}
                        {a === "right" && <FormatAlignRight />}
                      </button>
                    ))}
                  </div>
                </PropRow>
                <PropRow label="Text Color">
                  <input type="color" className={styles.propInput} value={el.textColor ?? "#000000"} onChange={(e) => patchEl({ textColor: e.target.value })} />
                </PropRow>
              </>
            )}

            {el.type === "image" && (
              <ImageUploadControls
                imageData={el.imageData}
                imageObjectFit={el.imageObjectFit ?? "contain"}
                onChange={(patch) => patchEl(patch)}
              />
            )}
          </>
        )}

        {/* ── Label / Canvas ── */}
        <div className={styles.propSection}>Label</div>
        <PropNum label="Width (mm)" value={config.labelWidth} onChange={cfg("labelWidth")} min={1} step={0.5} />
        <PropNum label="Height (mm)" value={config.labelHeight} onChange={cfg("labelHeight")} min={1} step={0.5} />
        <PropSelect
          label="Unit"
          value={config.unit}
          onChange={cfg("unit")}
          options={[{ value: "mm", label: "mm" }, { value: "inch", label: "inch" }, { value: "dots", label: "dots" }]}
        />
        <PropSelect
          label="Orientation"
          value={config.orientation}
          onChange={cfg("orientation")}
          options={[{ value: "portrait", label: "Portrait" }, { value: "landscape", label: "Landscape" }]}
        />
        <PropRow label="Background Color">
          <input type="color" className={styles.propInput} value={config.backgroundColor} onChange={(e) => onConfigChange({ backgroundColor: e.target.value })} />
        </PropRow>

        {/* ── ThermalLabel (Printer) ── */}
        <div className={styles.propSection}>ThermalLabel</div>
        <PropNum label="Batch Cut" value={config.batchCut} onChange={cfg("batchCut")} />
        <PropCheck label="Cut After Printing" value={config.cutAfterPrinting} onChange={cfg("cutAfterPrinting")} />
        <PropNum label="Print Speed" value={config.printSpeed} onChange={cfg("printSpeed")} />
        <PropCheck label="Print Mirror" value={config.printMirror} onChange={cfg("printMirror")} />
        <PropCheck label="Is Continuous" value={config.isContinuous} onChange={cfg("isContinuous")} />

        {/* ── Media / Calibration ── */}
        <div className={styles.propSection}>Media / Calibration</div>
        <PropNum label="Gap Length" value={config.gapLength} onChange={cfg("gapLength")} step={0.5} />
        <PropNum label="Mark Length" value={config.markLength} onChange={cfg("markLength")} step={0.5} />
        <PropNum label="Offset Length" value={config.offsetLength} onChange={cfg("offsetLength")} step={0.5} />

        {/* ── Sheet Configuration ── */}
        <div className={styles.propSection}>Sheet Configuration</div>
        <PropNum label="Height (mm)" value={config.sheetLabelHeight} onChange={cfg("sheetLabelHeight")} step={0.5} />
        <PropNum label="Labels Per Row" value={config.labelsPerRow} onChange={cfg("labelsPerRow")} min={1} />
        <PropNum label="Labels Count" value={config.sheetLabelsCount} onChange={cfg("sheetLabelsCount")} min={1} />
        <PropNum label="Labels Horizontal Gap" value={config.labelsHorizontalGap} onChange={cfg("labelsHorizontalGap")} step={0.5} />
        <PropNum label="Margin Top" value={config.marginTop} onChange={cfg("marginTop")} step={0.5} />
        <PropNum label="Margin Bottom" value={config.marginBottom} onChange={cfg("marginBottom")} step={0.5} />
        <PropNum label="Margin Left" value={config.marginLeft} onChange={cfg("marginLeft")} step={0.5} />
        <PropNum label="Margin Right" value={config.marginRight} onChange={cfg("marginRight")} step={0.5} />

        {/* ── Description ── */}
        <div className={styles.propSection}>Description</div>
        <div className={styles.propRow} style={{ alignItems: "flex-start", paddingTop: 6, paddingBottom: 6 }}>
          <div className={styles.propValue} style={{ flex: 1 }}>
            <textarea
              className={styles.propTextarea}
              value={config.description}
              onChange={(e) => onConfigChange({ description: e.target.value })}
              placeholder="Optional description..."
              rows={3}
            />
          </div>
        </div>

        {/* ── Status ── */}
        <div className={styles.propSection}>Status</div>
        <PropCheck label="Default Template" value={config.isDefault} onChange={cfg("isDefault")} />
        <PropCheck label="Active" value={config.isActive} onChange={cfg("isActive")} />

      </div>
    </aside>
  );
};

/* ─────────────────────────────────────────────────────────────────── */
/*  Toolbar                                                            */
/* ─────────────────────────────────────────────────────────────────── */
interface ToolbarProps {
  presentTypes: Set<ElementType>;
  selectedId: string | null;
  canUndo: boolean;
  canRedo: boolean;
  onAddElement: (type: ElementType) => void;
  onDelete: () => void;
  onDuplicate: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
}

const Toolbar: React.FC<ToolbarProps> = ({
  presentTypes, selectedId, canUndo, canRedo,
  onAddElement, onDelete, onDuplicate, onUndo, onRedo, onZoomIn, onZoomOut,
}) => {
  const toolBtn = (
    title: string,
    icon: React.ReactNode,
    onClick: () => void,
    opts: { disabled?: boolean; danger?: boolean; draggable?: boolean; dragType?: ElementType } = {}
  ) => {
    const cls = [
      styles.toolBtn,
      opts.disabled ? styles.toolBtnDisabled : "",
      opts.danger ? styles.toolBtnDanger : "",
    ].filter(Boolean).join(" ");

    const handleDragStart = opts.draggable && opts.dragType
      ? (e: React.DragEvent) => {
          e.dataTransfer.setData("elementType", opts.dragType!);
          e.dataTransfer.effectAllowed = "copy";
        }
      : undefined;

    return (
      <Tooltip title={title} placement="bottom" key={title}>
        <button
          className={cls}
          onClick={opts.disabled ? undefined : onClick}
          draggable={opts.draggable && !opts.disabled}
          onDragStart={handleDragStart}
          title={title}
        >
          {icon}
        </button>
      </Tooltip>
    );
  };

  return (
    <div className={styles.toolbar}>
      {/* Edit */}
      {toolBtn("Undo", <UndoIcon />, onUndo, { disabled: !canUndo })}
      {toolBtn("Redo", <RedoIcon />, onRedo, { disabled: !canRedo })}

      <div className={styles.toolbarSep} />

      {/* Add elements — click to add OR drag to canvas */}
      {toolBtn(
        `Add Barcode${presentTypes.has("barcode") ? " (already on canvas)" : " — click or drag"}`,
        <BarcodeIcon />,
        () => onAddElement("barcode"),
        { disabled: presentTypes.has("barcode"), draggable: true, dragType: "barcode" }
      )}
      {toolBtn(
        `Add QR Code${presentTypes.has("qrcode") ? " (already on canvas)" : " — click or drag"}`,
        <QrCodeIcon />,
        () => onAddElement("qrcode"),
        { disabled: presentTypes.has("qrcode"), draggable: true, dragType: "qrcode" }
      )}
      {toolBtn(
        "Add Text — click or drag",
        <TextIcon />,
        () => onAddElement("text"),
        { draggable: true, dragType: "text" }
      )}
      {toolBtn(
        `Add Image${presentTypes.has("image") ? " (already on canvas)" : " — click or drag"}`,
        <ImageIcon />,
        () => onAddElement("image"),
        { disabled: presentTypes.has("image"), draggable: true, dragType: "image" }
      )}

      <div className={styles.toolbarSep} />

      {/* Selection operations */}
      {toolBtn("Duplicate", <CopyIcon />, onDuplicate, { disabled: !selectedId })}
      {toolBtn("Delete", <DeleteIcon />, onDelete, { disabled: !selectedId, danger: true })}

      <div className={styles.toolbarSep} />

      {/* Zoom */}
      {toolBtn("Zoom In", <ZoomInIcon />, onZoomIn)}
      {toolBtn("Zoom Out", <ZoomOutIcon />, onZoomOut)}
    </div>
  );
};

/* ─────────────────────────────────────────────────────────────────── */
/*  Undo/redo history                                                  */
/* ─────────────────────────────────────────────────────────────────── */
const MAX_HISTORY = 30;

function useHistory<T>(initial: T) {
  // Keep stack + index in one atomic state so they never get out of sync.
  const [state, setState] = useState<{ stack: T[]; index: number }>({
    stack: [initial],
    index: 0,
  });

  const current = state.stack[state.index] ?? initial;

  const push = useCallback((next: T) => {
    setState(({ stack, index }: { stack: T[]; index: number }) => {
      const newStack = [...stack.slice(0, index + 1), next];
      // Cap history so base64 image data in elements doesn't accumulate unboundedly
      const trimmed = newStack.length > MAX_HISTORY
        ? newStack.slice(newStack.length - MAX_HISTORY)
        : newStack;
      return { stack: trimmed, index: trimmed.length - 1 };
    });
  }, []);

  const undo = useCallback(() => {
    setState(({ stack, index }: { stack: T[]; index: number }) => ({ stack, index: Math.max(0, index - 1) }));
  }, []);

  const redo = useCallback(() => {
    setState(({ stack, index }: { stack: T[]; index: number }) => ({ stack, index: Math.min(stack.length - 1, index + 1) }));
  }, []);

  return {
    current,
    push,
    undo,
    redo,
    canUndo: state.index > 0,
    canRedo: state.index < state.stack.length - 1,
  };
}

/* ─────────────────────────────────────────────────────────────────── */
/*  Main page                                                          */
/* ─────────────────────────────────────────────────────────────────── */
type TabKey = "design" | "preview";

const AssetTagTemplateDesigner: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = Boolean(id);
  const { showToast } = useToast();

  const { data: apiData, isLoading: isLoadingData } = useGetAssetTagTemplateQuery(id!, { skip: !id });
  const [createTemplate, { isLoading: isCreating }] = useCreateAssetTagTemplateMutation();
  const [updateTemplate, { isLoading: isUpdating }] = useUpdateAssetTagTemplateMutation();
  const isSaving = isCreating || isUpdating;

  /* ── State ─────────────────────────────────────────────────────── */
  const [config, setConfig] = useState<TemplateConfig>(DEFAULT_CONFIG);
  const elemHistory = useHistory<CanvasElement[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("design");
  const [zoomLevel, setZoomLevel] = useState(1);

  const elements = elemHistory.current;

  /* Populate from API */
  useEffect(() => {
    if (apiData) {
      setConfig(apiToConfig(apiData));
      const loaded = apiToElements(apiData);
      elemHistory.push(loaded);

      // Image bytes live behind an authenticated endpoint, so they're
      // fetched separately and patched in once ready.
      loadImagePreviews(loaded).then((previews) => {
        if (previews.size === 0) return;
        elemHistory.push(
          loaded.map((el) => (previews.has(el.id) ? { ...el, imageData: previews.get(el.id) } : el))
        );
      });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [apiData]);

  const patchConfig = useCallback((p: Partial<TemplateConfig>) => setConfig((c) => ({ ...c, ...p })), []);

  /* ── Element operations ────────────────────────────────────────── */
  const pushElements = useCallback((next: CanvasElement[]) => elemHistory.push(next), [elemHistory]);

  const handleAddElement = useCallback((type: ElementType) => {
    if (!canAddType(type, elements)) return;
    const lw = config.labelWidth;
    const lh = config.labelHeight;
    // Scale element down if it's bigger than the label
    const rawW = DEFAULT_SIZES[type].width;
    const rawH = DEFAULT_SIZES[type].height;
    const fitScale = Math.min(1, (lw * 0.8) / rawW, (lh * 0.8) / rawH);
    const width = +(rawW * fitScale).toFixed(2);
    const height = +(rawH * fitScale).toFixed(2);
    // Stagger stacked text boxes so each new one doesn't land exactly on top of the last.
    const textCount = elements.filter((e) => e.type === "text").length;
    const stackOffset = type === "text" ? textCount * 4 : 0;
    const el: CanvasElement = {
      id: uid(), type,
      x: Math.max(0, (lw - width) / 2 + stackOffset),
      y: Math.max(0, (lh - height) / 2 + stackOffset),
      width, height,
      ...(type === "text" && {
        text: "{asset_tag}", fontName: "Helvetica", fontSize: 8,
        textAlign: "center", textColor: "#000000", bold: false, italic: false,
      }),
    };
    pushElements([...elements, el]);
    setSelectedId(el.id);
  }, [elements, config.labelWidth, config.labelHeight, pushElements]);

  const handleDrop = useCallback((type: ElementType, dropX: number, dropY: number) => {
    if (!canAddType(type, elements)) return;
    const lw = config.labelWidth;
    const lh = config.labelHeight;
    const rawW = DEFAULT_SIZES[type].width;
    const rawH = DEFAULT_SIZES[type].height;
    const fitScale = Math.min(1, (lw * 0.8) / rawW, (lh * 0.8) / rawH);
    const width = +(rawW * fitScale).toFixed(2);
    const height = +(rawH * fitScale).toFixed(2);
    const el: CanvasElement = {
      id: uid(), type,
      x: Math.max(0, Math.min(dropX - width / 2, lw - width)),
      y: Math.max(0, Math.min(dropY - height / 2, lh - height)),
      width, height,
      ...(type === "text" && {
        text: "{asset_tag}", fontName: "Helvetica", fontSize: 8,
        textAlign: "center", textColor: "#000000", bold: false, italic: false,
      }),
    };
    pushElements([...elements, el]);
    setSelectedId(el.id);
  }, [elements, config.labelWidth, config.labelHeight, pushElements]);

  const handleMove = useCallback((id: string, x: number, y: number) => {
    pushElements(elements.map((e) => (e.id === id ? { ...e, x, y } : e)));
  }, [elements, pushElements]);

  const handleResize = useCallback((id: string, width: number, height: number) => {
    pushElements(elements.map((e) => (e.id === id ? { ...e, width, height } : e)));
  }, [elements, pushElements]);

  const handleElementChange = useCallback((id: string, patch: Partial<CanvasElement>) => {
    pushElements(elements.map((e) => (e.id === id ? { ...e, ...patch } : e)));
  }, [elements, pushElements]);

  const handleDelete = useCallback((id?: string) => {
    const target = id ?? selectedId;
    if (!target) return;
    pushElements(elements.filter((e) => e.id !== target));
    setSelectedId(null);
  }, [elements, selectedId, pushElements]);

  const handleDuplicate = useCallback(() => {
    const el = elements.find((e) => e.id === selectedId);
    if (!el) return;
    const copy: CanvasElement = { ...el, id: uid(), x: el.x + 4, y: el.y + 4 };
    pushElements([...elements, copy]);
    setSelectedId(copy.id);
  }, [elements, selectedId, pushElements]);

  /* ── Save ──────────────────────────────────────────────────────── */
  const handleSave = async () => {
    if (!config.name.trim()) {
      showToast("Template name is required", "error");
      return;
    }
    const hasBarcode = elements.some((e) => e.type === "barcode");
    const hasQRCode = elements.some((e) => e.type === "qrcode");
    if (!hasBarcode && !hasQRCode) {
      showToast("Please add at least a Barcode or QR Code element to the template", "error");
      return;
    }
    const imageEl = elements.find((e) => e.type === "image");
    if (imageEl && !imageEl.imageData) {
      showToast("Please upload an image or remove the image element from the canvas", "error");
      return;
    }
    try {
      const payload = buildPayload(config, elements);
      const formData = buildFormData(payload, elements);
      if (isEdit) {
        await updateTemplate({ id: id!, body: formData }).unwrap();
        showToast("Template updated successfully", "success");
      } else {
        await createTemplate(formData).unwrap();
        showToast("Template created successfully", "success");
      }
      navigate("/asset-tag-template");
    } catch {
      showToast("Failed to save template", "error");
    }
  };

  /* ── Loading ───────────────────────────────────────────────────── */
  if (isEdit && isLoadingData) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100vh" }}>
        <CircularProgress />
      </div>
    );
  }

  const presentTypes = new Set(elements.map((e) => e.type));
  const selectedElement = elements.find((e) => e.id === selectedId);

  return (
    <div className={styles.designerPage}>
      {/* ── Header ─────────────────────────────────────────────── */}
      <header className={styles.designerHeader}>
        <div className={styles.headerLeft}>
          <IconButton size="small" onClick={() => navigate("/asset-tag-template")} title="Back to list">
            <ArrowBackIcon fontSize="small" />
          </IconButton>
          <span className={styles.headerTitle}>
            {isEdit ? "Edit Template" : "Create Template"}
          </span>
        </div>

        <div className={styles.headerTabs}>
          <span
            className={`${styles.headerTab} ${activeTab === "design" ? styles.headerTabActive : ""}`}
            onClick={() => setActiveTab("design")}
          >
            Design Template
          </span>
          <span
            className={`${styles.headerTab} ${activeTab === "preview" ? styles.headerTabActive : ""}`}
            onClick={() => setActiveTab("preview")}
          >
            Print Preview
          </span>
        </div>

        <div className={styles.headerActions}>
          <Button variant="outlined" size="small" onClick={() => navigate("/asset-tag-template")}>
            Cancel
          </Button>
          <Button
            variant="contained"
            size="small"
            startIcon={isSaving ? <CircularProgress size={14} color="inherit" /> : <SaveIcon />}
            onClick={handleSave}
            disabled={isSaving}
          >
            {isEdit ? "Update" : "Save"}
          </Button>
        </div>
      </header>

      {activeTab === "design" && (
        <>
          {/* ── Toolbar ──────────────────────────────────────────── */}
          <Toolbar
            presentTypes={presentTypes}
            selectedId={selectedId}
            canUndo={elemHistory.canUndo}
            canRedo={elemHistory.canRedo}
            onAddElement={handleAddElement}
            onDelete={() => handleDelete()}
            onDuplicate={handleDuplicate}
            onUndo={elemHistory.undo}
            onRedo={elemHistory.redo}
            onZoomIn={() => setZoomLevel((z) => Math.min(z + 0.2, 3))}
            onZoomOut={() => setZoomLevel((z) => Math.max(z - 0.2, 0.3))}
          />

          {/* ── Body ─────────────────────────────────────────────── */}
          <div className={styles.designerBody}>
            <DesignerCanvas
              elements={elements}
              selectedId={selectedId}
              labelWidth={config.labelWidth}
              labelHeight={config.labelHeight}
              backgroundColor={config.backgroundColor}
              zoomOverride={zoomLevel}
              onDrop={handleDrop}
              onSelect={setSelectedId}
              onMove={handleMove}
              onResize={handleResize}
              onDelete={handleDelete}
            />

            <PropertiesPanel
              config={config}
              selectedElement={selectedElement}
              onConfigChange={patchConfig}
              onElementChange={handleElementChange}
            />
          </div>
        </>
      )}

      {activeTab === "preview" && (
        <PrintPreviewTab config={config} elements={elements} />
      )}
    </div>
  );
};

/* ─────────────────────────────────────────────────────────────────── */
/*  Print Preview tab                                                  */
/* ─────────────────────────────────────────────────────────────────── */


const PrintPreviewTab: React.FC<{ config: TemplateConfig; elements: CanvasElement[] }> = ({ config, elements }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // Cache decoded images by their data URL so the same image is never reloaded
  const imgCacheRef = useRef<Map<string, HTMLImageElement>>(new Map());
  const scale = Math.min(600 / config.labelWidth, 400 / config.labelHeight);
  const cw = Math.round(config.labelWidth * scale);
  const ch = Math.round(config.labelHeight * scale);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Pre-load every image element, serving from cache when already decoded
    const loadImg = (src: string): Promise<HTMLImageElement> => {
      const cached = imgCacheRef.current.get(src);
      if (cached) return Promise.resolve(cached);
      return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => { imgCacheRef.current.set(src, img); resolve(img); };
        img.onerror = reject;
        img.src = src;
      });
    };

    const imageEls = elements.filter((el) => el.type === "image" && el.imageData);
    Promise.all(
      imageEls.map((el) =>
        loadImg(el.imageData!).then((img) => [el.id, img] as const).catch(() => null)
      )
    ).then((results) => {
      const imgMap = new Map<string, HTMLImageElement>(
        results.filter((r): r is [string, HTMLImageElement] => r !== null)
      );

      ctx.fillStyle = config.backgroundColor;
      ctx.fillRect(0, 0, cw, ch);

      elements.forEach((el) => {
        const px = el.x * scale;
        const py = el.y * scale;
        const pw = el.width * scale;
        const ph = el.height * scale;

        if (el.type === "barcode") {
          ctx.fillStyle = "#fff";
          ctx.fillRect(px, py, pw, ph);
          ctx.fillStyle = "#111";
          BARCODE_BARS.forEach(([bx, bw]) => {
            ctx.fillRect(px + (bx / 100) * pw, py + ph * 0.06, (bw / 100) * pw, ph * 0.74);
          });
          ctx.fillStyle = "#333";
          ctx.font = `${Math.max(5, ph * 0.14)}px monospace`;
          ctx.textAlign = "center";
          ctx.textBaseline = "alphabetic";
          ctx.fillText("1234567890", px + pw / 2, py + ph * 0.97);
        } else if (el.type === "qrcode") {
          ctx.fillStyle = "#fff";
          ctx.fillRect(px, py, pw, ph);
          const cellW = pw / QR_SIZE;
          const cellH = ph / QR_SIZE;
          ctx.fillStyle = "#111";
          QR_MATRIX.forEach((v, i) => {
            if (v) {
              const col = i % QR_SIZE;
              const row = Math.floor(i / QR_SIZE);
              ctx.fillRect(px + col * cellW, py + row * cellH, Math.ceil(cellW), Math.ceil(cellH));
            }
          });
        } else if (el.type === "image") {
          const img = imgMap.get(el.id);
          if (img) {
            ctx.save();
            ctx.drawImage(img, px, py, pw, ph);
            ctx.restore();
          } else {
            // Placeholder when no image uploaded
            ctx.fillStyle = "#f0f4f8";
            ctx.fillRect(px, py, pw, ph);
            ctx.strokeStyle = "#c8cfd8";
            ctx.lineWidth = 1;
            ctx.strokeRect(px, py, pw, ph);
          }
        } else if (el.type === "text") {
          const text = resolvePreviewText(el.text ?? "");
          const fs = Math.max(7, (el.fontSize ?? 8) * 0.352 * scale);
          ctx.font = `${el.italic ? "italic " : ""}${el.bold ? "bold " : ""}${fs}px ${el.fontName ?? "Arial"}, Arial`;
          ctx.fillStyle = el.textColor ?? "#000";
          ctx.textAlign = (el.textAlign ?? "center") as CanvasTextAlign;
          ctx.textBaseline = "middle";
          const tx = el.textAlign === "left" ? px : el.textAlign === "right" ? px + pw : px + pw / 2;
          ctx.fillText(text, tx, py + ph / 2, pw);
        }
      });
    });
  }, [config, elements, cw, ch, scale]);

  return (
    <div className={styles.previewArea}>
      <canvas ref={canvasRef} width={cw} height={ch} style={{ boxShadow: "0 4px 16px rgba(0,0,0,0.25)" }} />
    </div>
  );
};

export default AssetTagTemplateDesigner;
