import { getDocumentUrl } from "@/services/documentService";
import { CanvasElement, ElementType } from "./DesignerCanvas";

/**
 * Reconstruct canvas elements from the API's `elements` array. Shared by the
 * designer (editable) and the read-only detail view — both need the same
 * z_index ordering and the same bottom-up-to-top-down y-flip.
 */
export function apiElementsToCanvasElements(rawElements: any[], labelHeight: number): CanvasElement[] {
  return [...rawElements]
    .sort((a, b) => (Number(a.z_index) || 0) - (Number(b.z_index) || 0))
    .map((el): CanvasElement => {
      const width = Number(el.width) || 10;
      const height = Number(el.height) || 10;
      const config = el.config || {};
      const base: CanvasElement = {
        id: el.id,
        type: el.element_type as ElementType,
        x: Number(el.x) || 0,
        y: labelHeight - (Number(el.y) || 0) - height,
        width,
        height,
      };

      if (el.element_type === "text") {
        return {
          ...base,
          text: config.content ?? "{asset_tag}",
          fontName: config.font_name || "Helvetica",
          fontSize: Number(config.font_size) || 8,
          textAlign: (config.align as "left" | "center" | "right") || "center",
          textColor: config.color || "#000000",
          bold: false, italic: false,
        };
      }

      if (el.element_type === "image") {
        return {
          ...base,
          // The preview blob is fetched separately (see loadImagePreviews) —
          // image_document only gives us an id at this point, not bytes.
          imageDocumentId: el.image_document || undefined,
          imageObjectFit: (config.object_fit as "contain" | "cover" | "fill") || "contain",
        };
      }

      return base;
    });
}

/** Fetch the actual bytes for each image element's Document and turn them into a blob: URL for preview. */
export async function loadImagePreviews(elements: CanvasElement[]): Promise<Map<string, string>> {
  const previews = new Map<string, string>();
  const imageEls = elements.filter((el) => el.type === "image" && el.imageDocumentId);

  await Promise.all(
    imageEls.map(async (el) => {
      try {
        previews.set(el.id, await getDocumentUrl(el.imageDocumentId!));
      } catch {
        // Leave this element without a preview — the canvas already shows a
        // placeholder box when imageData is unset.
      }
    })
  );

  return previews;
}

/** True when an image element's `imageData` is a fresh, not-yet-uploaded capture rather than a loaded preview. */
export function isFreshImageUpload(el: CanvasElement): boolean {
  return typeof el.imageData === "string" && el.imageData.startsWith("data:");
}
