import React, { useRef, useState, useCallback } from "react";
import styles from "./AssetTagTemplateDesigner.module.scss";

export type ElementType = "barcode" | "qrcode" | "image" | "text";

// Sample values used to preview text placeholders in the design canvas —
// matches what the backend substitutes with real asset data at print time.
const PREVIEW_SAMPLE: Record<string, string> = {
  "{asset_tag}":     "AST-0001",
  "{asset_name}":    "Laptop Pro",
  "{serial_number}": "SN-12345",
  "{category}":      "IT Equipment",
};

export function resolvePreviewText(template: string): string {
  return Object.entries(PREVIEW_SAMPLE).reduce(
    (s, [k, v]) => s.split(k).join(v),
    template,
  );
}

export interface CanvasElement {
  id: string;
  type: ElementType;
  // Top-left origin, in label units (mm / inch)
  x: number;
  y: number;
  width: number;
  height: number;
  // text-specific
  text?: string;
  fontName?: string;
  fontSize?: number;
  bold?: boolean;
  italic?: boolean;
  textAlign?: "left" | "center" | "right";
  textColor?: string;
  // image-specific
  imageData?: string; // preview source: a fresh "data:" upload, or a fetched blob: URL for an existing one
  imageDocumentId?: string; // backing Document id, once saved
  imageObjectFit?: "contain" | "cover" | "fill";
}

interface DesignerCanvasProps {
  elements: CanvasElement[];
  selectedId: string | null;
  labelWidth: number;
  labelHeight: number;
  backgroundColor: string;
  zoomOverride?: number;
  onDrop: (type: ElementType, x: number, y: number) => void;
  onSelect: (id: string | null) => void;
  onMove: (id: string, x: number, y: number) => void;
  onResize: (id: string, width: number, height: number) => void;
  onDelete: (id: string) => void;
}

const CANVAS_MAX_W = 580;
const CANVAS_MAX_H = 420;


/* ── Element visual renderers ─────────────────────────────────────────────── */

// [x, width] pairs in a 100-unit coordinate space for a Code-128-style barcode placeholder
export const BARCODE_BARS: [number, number][] = [
  [2,2],[5,1],[7,1.5],[10,2],[13.5,1],[16,2],[19,1],[21.5,1.5],
  [24,2],[27,1],[29,1.5],[32,2.5],[36,1],[38,2],[41,1],[43,1.5],
  [46,2],[49.5,1],[52,2],[55,1],[57,1.5],[60,2],[63,2.5],[67,1],
  [69,1.5],[71.5,2],[74.5,1],[76.5,1.5],[79,2],[82.5,1],[85,2],[88,1],
  [90,1.5],[93,2],[96,2.5],
];

const BarcodeVisual: React.FC = () => (
  <svg
    width="100%"
    height="100%"
    viewBox="0 0 100 36"
    preserveAspectRatio="xMidYMid meet"
    style={{ display: "block" }}
  >
    <rect width="100" height="36" fill="#fff" />
    {BARCODE_BARS.map(([x, w], i) => (
      <rect key={i} x={x} y={2} width={w} height={26} fill="#111" />
    ))}
    <text x="50" y="35" textAnchor="middle" fontSize="6" fontFamily="monospace" fill="#333">
      1234567890
    </text>
  </svg>
);

// Full 21×21 QR Version-1 matrix: finder patterns, timing, format info, data fill
export const QR_SIZE = 21;
function buildQrMatrix(): number[] {
  const m = new Array(QR_SIZE * QR_SIZE).fill(0);
  const set = (r: number, c: number, v: number) => {
    if (r >= 0 && r < QR_SIZE && c >= 0 && c < QR_SIZE) m[r * QR_SIZE + c] = v;
  };

  // 7×7 finder pattern: outer border dark, white ring, 3×3 dark center
  const drawFinder = (r: number, c: number) => {
    for (let dr = 0; dr < 7; dr++) {
      for (let dc = 0; dc < 7; dc++) {
        const outer = dr === 0 || dr === 6 || dc === 0 || dc === 6;
        const inner = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
        set(r + dr, c + dc, (outer || inner) ? 1 : 0);
      }
    }
  };

  drawFinder(0, 0);   // top-left  (rows 0-6, cols 0-6)
  drawFinder(0, 14);  // top-right (rows 0-6, cols 14-20)
  drawFinder(14, 0);  // bot-left  (rows 14-20, cols 0-6)

  // 1-module white separators around each finder
  for (let i = 0; i <= 7; i++) {
    set(7, i, 0);       set(i, 7, 0);       // below / right of top-left
    set(7, 13 + i, 0);  set(i, 13, 0);      // below / left  of top-right
    set(13, i, 0);      set(13 + i, 7, 0);  // above / right of bot-left
  }

  // Timing strips on row 6 and col 6 (dark at even positions 8,10,12)
  for (let i = 8; i <= 12; i++) {
    const v = i % 2 === 0 ? 1 : 0;
    set(6, i, v);
    set(i, 6, v);
  }

  // Dark module (always dark)
  set(13, 8, 1);

  // Format info strips (simplified visual pattern, not real encoding)
  const fmt = [1, 0, 1, 1, 0, 0, 0, 1, 0, 1, 1, 0, 1, 1, 1];
  for (let i = 0; i < 6; i++) { set(8, i, fmt[i]); set(i, 8, fmt[5 - i]); }
  set(8, 7, 0); set(7, 8, 0);
  set(8, 8, fmt[6]);
  for (let i = 0; i < 8; i++) set(8, 13 + i, fmt[7 + (i % 8)]);
  for (let i = 0; i < 7; i++) set(14 + i, 8, fmt[i]);

  // Which cells are function modules (finder, separator, timing, format, dark)
  const isFunc = (r: number, c: number) =>
    (r <= 8 && c <= 8) ||    // top-left region
    (r <= 8 && c >= 13) ||   // top-right region
    (r >= 13 && c <= 8) ||   // bot-left region
    r === 6 || c === 6;      // timing rows/cols (fully occupied by function modules in v1)

  // Data area: fill every non-function module using mask pattern 0 ((r+c)%2===0 → flip)
  // applied to a fixed bit stream that produces a visually balanced result
  const bits = [
    0,0,1,0,0,0,0,1, 1,1,1,0,1,1,0,0, 0,1,0,1,0,1,1,0,
    1,0,1,0,0,0,1,1, 1,0,1,0,0,1,0,1, 0,1,1,0,0,1,1,0,
    1,0,1,0,1,1,0,0, 0,1,0,1,1,0,1,0, 1,1,0,0,1,0,0,1,
    1,1,0,1,0,1,0,0, 1,0,1,1,0,0,0,1, 1,0,1,0,1,0,0,1,
    0,1,0,1,1,0,1,1, 0,0,1,0,1,0,1,1, 0,1,0,0,1,1,0,0,
    1,0,1,0,0,1,0,1, 0,1,1,0,0,1,1,0, 1,0,1,1,0,1,0,0,
    0,1,0,0,0,1,1,0, 1,1,1,0,1,0,1,1, 0,1,0,0,1,0,1,0,
    1,0,1,1,0,0,1,0, 1,1,0,1,0,1,1,0, 0,1,1,1,0,0,1,1,
  ];
  let si = 0;
  for (let r = 0; r < QR_SIZE; r++) {
    for (let c = 0; c < QR_SIZE; c++) {
      if (!isFunc(r, c)) {
        const raw = bits[si++ % bits.length];
        set(r, c, (r + c) % 2 === 0 ? 1 - raw : raw);
      }
    }
  }

  return m;
}

export const QR_MATRIX = buildQrMatrix();

const QRVisual: React.FC = () => (
  <svg
    width="100%"
    height="100%"
    viewBox={`0 0 ${QR_SIZE} ${QR_SIZE}`}
    preserveAspectRatio="xMidYMid meet"
    style={{ display: "block" }}
    shapeRendering="crispEdges"
  >
    <rect width={QR_SIZE} height={QR_SIZE} fill="#fff" />
    {QR_MATRIX.map((v, i) =>
      v ? (
        <rect
          key={i}
          x={i % QR_SIZE}
          y={Math.floor(i / QR_SIZE)}
          width={1}
          height={1}
          fill="#111"
        />
      ) : null
    )}
  </svg>
);

const ImageVisual: React.FC<{ element: CanvasElement }> = ({ element }) => {
  if (element.imageData) {
    return (
      <div className={`${styles.elementInner} ${styles.imageInner}`} style={{ padding: 0 }}>
        <img
          src={element.imageData}
          alt="label graphic"
          style={{
            width: "100%",
            height: "100%",
            objectFit: element.imageObjectFit ?? "contain",
            display: "block",
          }}
        />
      </div>
    );
  }
  return (
    <div className={`${styles.elementInner} ${styles.imageInner}`}>
      <svg width="24" height="20" viewBox="0 0 24 20" fill="none">
        <rect x="1" y="1" width="22" height="18" rx="2" stroke="#aab" strokeWidth="1.5" />
        <circle cx="8" cy="7" r="2.5" fill="#aab" />
        <path d="M1 14l6-5 4 4 3-3 9 6" stroke="#aab" strokeWidth="1.5" strokeLinejoin="round" />
      </svg>
      <span className={styles.imageLabel}>Click to upload</span>
    </div>
  );
};

interface TextVisualProps {
  element: CanvasElement;
  scale: number;
}

const TextVisual: React.FC<TextVisualProps> = ({ element, scale }) => {
  const fs = Math.max(8, (element.fontSize ?? 8) * 0.352 * scale);
  return (
    <div
      className={`${styles.elementInner} ${styles.textInner}`}
      style={{ justifyContent: element.textAlign === "left" ? "flex-start" : element.textAlign === "right" ? "flex-end" : "center" }}
    >
      <span
        style={{
          fontSize: fs,
          fontFamily: `${element.fontName ?? "Arial"}, Arial, sans-serif`,
          fontWeight: element.bold ? "bold" : "normal",
          fontStyle: element.italic ? "italic" : "normal",
          color: element.textColor ?? "#000000",
          textAlign: element.textAlign ?? "center",
        }}
      >
        {resolvePreviewText(element.text ?? "Text")}
      </span>
    </div>
  );
};

/* ── Main canvas component ────────────────────────────────────────────────── */

const DesignerCanvas: React.FC<DesignerCanvasProps> = ({
  elements,
  selectedId,
  labelWidth,
  labelHeight,
  backgroundColor,
  zoomOverride = 1,
  onDrop,
  onSelect,
  onMove,
  onResize,
  onDelete,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLDivElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const w = Math.max(labelWidth, 1);
  const h = Math.max(labelHeight, 1);
  const baseScale = Math.min(CANVAS_MAX_W / w, CANVAS_MAX_H / h);
  const scale = baseScale * zoomOverride;
  const canvasW = Math.round(w * scale);
  const canvasH = Math.round(h * scale);

  // Track active drag op
  const dragOp = useRef<{
    id: string;
    kind: "move" | "resize";
    startClientX: number;
    startClientY: number;
    origX: number;
    origY: number;
    origW: number;
    origH: number;
  } | null>(null);

  const getPosOnCanvas = useCallback(
    (clientX: number, clientY: number) => {
      const rect = canvasRef.current?.getBoundingClientRect();
      if (!rect) return { x: 0, y: 0 };
      return {
        x: (clientX - rect.left) / scale,
        y: (clientY - rect.top) / scale,
      };
    },
    [scale]
  );

  /* ── Palette → canvas drop ──────────────────────────────────────────────── */

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    setIsDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    // Only clear when leaving the canvas entirely
    if (!canvasRef.current?.contains(e.relatedTarget as Node)) {
      setIsDragOver(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    const type = e.dataTransfer.getData("elementType") as ElementType;
    if (!type) return;
    const pos = getPosOnCanvas(e.clientX, e.clientY);
    onDrop(type, Math.max(0, pos.x), Math.max(0, pos.y));
  };

  /* ── Element pointer events ─────────────────────────────────────────────── */

  const handleElementPointerDown = (
    e: React.PointerEvent,
    el: CanvasElement,
    kind: "move" | "resize"
  ) => {
    e.stopPropagation();
    e.preventDefault();
    onSelect(el.id);
    dragOp.current = {
      id: el.id,
      kind,
      startClientX: e.clientX,
      startClientY: e.clientY,
      origX: el.x,
      origY: el.y,
      origW: el.width,
      origH: el.height,
    };
    // Capture on the container so pointer events stay active during fast moves
    containerRef.current?.setPointerCapture(e.pointerId);
  };

  const handleContainerPointerMove = useCallback(
    (e: React.PointerEvent) => {
      const op = dragOp.current;
      if (!op) return;
      const dx = (e.clientX - op.startClientX) / scale;
      const dy = (e.clientY - op.startClientY) / scale;

      if (op.kind === "move") {
        // Clamp so the entire element stays within label bounds
        const nx = Math.max(0, Math.min(op.origX + dx, Math.max(0, w - op.origW)));
        const ny = Math.max(0, Math.min(op.origY + dy, Math.max(0, h - op.origH)));
        onMove(op.id, nx, ny);
      } else {
        // Resize: don't let element exceed label bounds
        const nw = Math.max(4, Math.min(op.origW + dx, w - op.origX));
        const nh = Math.max(4, Math.min(op.origH + dy, h - op.origY));
        onResize(op.id, nw, nh);
      }
    },
    [scale, w, h, onMove, onResize]
  );

  const handleContainerPointerUp = useCallback(() => {
    dragOp.current = null;
  }, []);

  /* ── Render each canvas element ─────────────────────────────────────────── */

  const renderElement = (el: CanvasElement) => {
    const selected = el.id === selectedId;
    const px = el.x * scale;
    const py = el.y * scale;
    const pw = Math.max(el.width * scale, 20);
    const ph = Math.max(el.height * scale, 10);

    return (
      <div
        key={el.id}
        className={`${styles.canvasElement} ${selected ? styles.elementSelected : ""}`}
        style={{ left: px, top: py, width: pw, height: ph }}
        onPointerDown={(e) => handleElementPointerDown(e, el, "move")}
        onClick={(e) => { e.stopPropagation(); onSelect(el.id); }}
      >
        {el.type === "barcode" && <BarcodeVisual />}
        {el.type === "qrcode" && <QRVisual />}
        {el.type === "image" && <ImageVisual element={el} />}
        {el.type === "text" && <TextVisual element={el} scale={scale} />}

        {/* Delete handle */}
        <button
          className={styles.deleteHandle}
          onPointerDown={(e) => e.stopPropagation()}
          onClick={(e) => { e.stopPropagation(); onDelete(el.id); }}
          title="Remove element"
        >
          ×
        </button>

        {/* Resize handle */}
        <div
          className={styles.resizeHandle}
          onPointerDown={(e) => { e.stopPropagation(); handleElementPointerDown(e, el, "resize"); }}
          title="Drag to resize"
        />
      </div>
    );
  };

  return (
    <div
      ref={containerRef}
      className={styles.canvasArea}
      onPointerMove={handleContainerPointerMove}
      onPointerUp={handleContainerPointerUp}
    >
      <div className={styles.canvasMeta}>
        {w} × {h} mm &nbsp;|&nbsp; Scale: {(scale * 100).toFixed(0)}%
      </div>

      <div
        ref={canvasRef}
        className={`${styles.canvasLabel} ${isDragOver ? styles.canvasLabelDragOver : ""}`}
        style={{ width: canvasW, height: canvasH, background: backgroundColor }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => onSelect(null)}
      >
        {elements.length === 0 && !isDragOver && (
          <div className={styles.canvasEmptyHint}>
            <span>↙</span>
            <span>Drag elements here</span>
          </div>
        )}

        {elements.map(renderElement)}

        {isDragOver && (
          <div className={styles.dropOverlay}>
            <span>+</span> Drop to place
          </div>
        )}
      </div>

      <div className={styles.canvasHint}>
        Drag from palette &rarr; drop on label &nbsp;·&nbsp; Drag elements to reposition &nbsp;·&nbsp; Drag corner to resize
      </div>
    </div>
  );
};

export default DesignerCanvas;
