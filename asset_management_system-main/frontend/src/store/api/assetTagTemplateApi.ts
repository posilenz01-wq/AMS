import { api } from "./api";

export interface AssetTagTemplate {
  id: string;

  name: string;

  template_type: "barcode" | "qrcode" | "both";

  label_width: number;
  label_height: number;

  barcode_x: number;
  barcode_y: number;
  barcode_width: number;
  barcode_height: number;

  qr_x: number;
  qr_y: number;
  qr_size: number;

  text: string;

  text_x: number;
  text_y: number;

  font_name: string;
  font_size: number;

  text_align: "left" | "center" | "right";

  is_default: boolean;
  is_active: boolean;

  created_at?: string;
  updated_at?: string;
}

export interface AssetTagTemplateListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: AssetTagTemplate[];
}

export interface AssetTagTemplatePayload
  extends Omit<
    AssetTagTemplate,
    "id" | "created_at" | "updated_at"
  > {}


export const assetTagTemplateApi = api.injectEndpoints({
  endpoints: (builder) => ({

    getAssetTagTemplates: builder.query<
      AssetTagTemplateListResponse,
      Record<string, any>
    >({
      query: (params) => ({
        url: "asset-tag-template/",
        params,
      }),

      providesTags: ["AssetTagTemplate"],
    }),

    getAssetTagTemplate: builder.query<
      AssetTagTemplate,
      string
    >({
      query: (id) => ({
        url: `asset-tag-template/${id}/`,
      }),

      providesTags: (_result, _error, id) => [
        {
          type: "AssetTagTemplate",
          id,
        },
      ],
    }),

    createAssetTagTemplate: builder.mutation<
      AssetTagTemplate,
      AssetTagTemplatePayload
    >({
      query: (body) => ({
        url: "asset-tag-template/",
        method: "POST",
        body,
      }),

      invalidatesTags: ["AssetTagTemplate"],
    }),

    updateAssetTagTemplate: builder.mutation<
      AssetTagTemplate,
      {
        id: string;
        body: Partial<AssetTagTemplatePayload>;
      }
    >({
      query: ({ id, body }) => ({
        url: `asset-tag-template/${id}/`,
        method: "PATCH",
        body,
      }),

      invalidatesTags: (_r, _e, { id }) => [
        "AssetTagTemplate",
        {
          type: "AssetTagTemplate",
          id,
        },
      ],
    }),

    deleteAssetTagTemplate: builder.mutation<
      void,
      string
    >({
      query: (id) => ({
        url: `asset-tag-template/${id}/`,
        method: "DELETE",
      }),

      invalidatesTags: ["AssetTagTemplate"],
    }),
  }),
});


export const {
  useGetAssetTagTemplatesQuery,
  useGetAssetTagTemplateQuery,
  useCreateAssetTagTemplateMutation,
  useUpdateAssetTagTemplateMutation,
  useDeleteAssetTagTemplateMutation,
} = assetTagTemplateApi;