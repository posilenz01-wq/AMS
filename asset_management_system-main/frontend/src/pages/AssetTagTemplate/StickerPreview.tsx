import React, { useEffect, useRef } from "react";

interface StickerPreviewValues {
  template_type?: string;
  label_width?: number | string;
  label_height?: number | string;
  background_color?: string;
  text_color?: string;
  text?: string;
  text_x?: number | string;
  text_y?: number | string;
  text_align?: string;
  font_size?: number | string;
  font_name?: string;
  barcode_x?: number | string;
  barcode_y?: number | string;
  barcode_width?: number | string;
  barcode_height?: number | string;
  qr_x?: number | string;
  qr_y?: number | string;
  qr_width?: number | string;
  qr_height?: number | string;
  [key: string]: any;
}

interface StickerPreviewProps {
  values: StickerPreviewValues;
}

const MAX_W = 320;
const MAX_H = 200;

const SAMPLE_VALUES: Record<string, string> = {
  "{asset_tag}": "AST-0001",
  "{asset_name}": "Laptop",
  "{serial_number}": "SN-12345",
  "{category}": "IT Equipment",
};

function resolveText(template: string): string {
  let result = template;
  for (const [placeholder, sample] of Object.entries(SAMPLE_VALUES)) {
    result = result.split(placeholder).join(sample);
  }
  result = result.replace(/(\s*\|\s*){2,}/g, " | ");
  result = result.replace(/^[\s|]+|[\s|]+$/g, "");
  return result || template;
}

const StickerPreview: React.FC<StickerPreviewProps> = ({ values }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const w = Math.max(Number(values.label_width) || 50, 1);
  const h = Math.max(Number(values.label_height) || 25, 1);
  const scale = Math.min(MAX_W / w, MAX_H / h);
  const screenW = Math.round(w * scale);
  const screenH = Math.round(h * scale);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const {
      template_type = "barcode",
      background_color = "#ffffff",
      text_color = "#000000",
      text = "{asset_tag}",
      text_x = 25,
      text_y = 2,
      text_align = "center",
      font_size = 8,
      font_name = "Arial",
      barcode_x = 5,
      barcode_y = 7,
      barcode_width = 40,
      barcode_height = 10,
      qr_x = 15,
      qr_y = 4,
      qr_width = 18,
      qr_height = 18,
    } = values;

    const showBarcode = template_type === "barcode" || template_type === "both";
    const showQr = template_type === "qrcode" || template_type === "both";

    // Background
    ctx.fillStyle = String(background_color || "#ffffff");
    ctx.fillRect(0, 0, screenW, screenH);

    // Barcode placeholder
    // ReportLab y=0 is bottom-left; canvas y=0 is top-left.
    // canvas_y = (label_h - reportlab_y - element_h) * scale
    if (showBarcode) {
      const bx = Number(barcode_x) * scale;
      const bh = Number(barcode_height) * scale;
      const bw = Number(barcode_width) * scale;
      const by = (h - Number(barcode_y) - Number(barcode_height)) * scale;

      ctx.fillStyle = "#cccccc";
      ctx.fillRect(bx, by, Math.max(bw, 1), Math.max(bh, 1));

      ctx.fillStyle = "#555555";
      ctx.font = `${Math.max(7, Math.min(9, bh * 0.55))}px Arial`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("BARCODE", bx + bw / 2, by + bh / 2);
    }

    // QR Code placeholder
    if (showQr) {
      const qx = Number(qr_x) * scale;
      const qh = Number(qr_height) * scale;
      const qw = Number(qr_width) * scale;
      const qy = (h - Number(qr_y) - Number(qr_height)) * scale;

      ctx.fillStyle = "#cccccc";
      ctx.fillRect(qx, qy, Math.max(qw, 1), Math.max(qh, 1));

      ctx.fillStyle = "#333333";
      ctx.font = `${Math.max(8, Math.min(qw, qh) * 0.4)}px Arial`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("QR", qx + qw / 2, qy + qh / 2);
    }

    // Text — mirrors backend auto-shrink: reduce font if text is wider than label
    const resolvedText = resolveText(String(text || "{asset_tag}"));
    const safeFontName = String(font_name || "Arial").replace(/[^a-zA-Z0-9 ,\-_]/g, "");

    // Base font size: convert pt → mm (0.352mm/pt) → canvas px
    let fontSize = Math.max(6, Number(font_size) * 0.352 * scale);
    ctx.font = `${fontSize}px ${safeFontName}, Arial, sans-serif`;

    if (resolvedText) {
      const textW = ctx.measureText(resolvedText).width;
      if (textW > screenW) {
        fontSize = Math.max(6, fontSize * (screenW / textW) * 0.95);
        ctx.font = `${fontSize}px ${safeFontName}, Arial, sans-serif`;
      }
    }

    ctx.fillStyle = String(text_color || "#000000");
    ctx.textBaseline = "alphabetic";

    // text_y is the baseline distance from bottom in ReportLab.
    // canvas_y (baseline from top) = (label_h - text_y) * scale
    const ty = (h - Number(text_y)) * scale;

    if (text_align === "left") {
      ctx.textAlign = "left";
      ctx.fillText(resolvedText, Number(text_x) * scale, ty);
    } else if (text_align === "right") {
      ctx.textAlign = "right";
      ctx.fillText(resolvedText, Number(text_x) * scale, ty);
    } else {
      ctx.textAlign = "center";
      ctx.fillText(resolvedText, screenW / 2, ty);
    }
  }, [values, w, h, scale, screenW, screenH]);

  return (
    <div style={{ padding: "8px 0" }}>
      <div style={{ fontSize: "0.8rem", color: "#666", marginBottom: 4 }}>
        Label: {w} &times; {h} mm &nbsp;|&nbsp; Scale: {(scale * 100).toFixed(0)}%
      </div>
      <canvas
        ref={canvasRef}
        width={screenW}
        height={screenH}
        style={{
          display: "block",
          border: "1px solid #ccc",
          margin: "8px auto",
        }}
      />
    </div>
  );
};

export default StickerPreview;
