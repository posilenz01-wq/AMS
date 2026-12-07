import { createApi } from '@reduxjs/toolkit/query/react';
import { createExtendedTokenBaseQuery } from './baseQuery';

// Define types for supplier
export interface Supplier {
  id: string;
  name: string;
  comments?: string;
  company?: {
    id: string;
    name: string;
  };
  total_assets?: number;
  created_at?: string;
  updated_at?: string;
}

export interface SupplierInput {
  name: string;
  comments?: string;
  company?: string;
}

export interface SupplierPaginatedResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Supplier[];
}

export interface SupplierFilter {
  search?: string;
  categoryId?: string;
  locationId?: string;
  transactionTypeId?: string;
  dropdown?: boolean;
  page?: number;
  limit?: number;
  sortBy?: string;
  ordering?: string;
}

export interface SupplierHistoryResponse {
  id: string;
  history_type: string;
  changed_fields: Record<string, any>;
  timestamp: string;
  user: {
    id: string;
    name: string;
  };
}

export const supplierApi = createApi({
  reducerPath: 'supplierApi',
  baseQuery: createExtendedTokenBaseQuery(''),
  tagTypes: ['Supplier', 'SupplierHistory'],
  endpoints: (builder) => ({
    getSuppliers: builder.query<SupplierPaginatedResponse, SupplierFilter | void>({
      query: (params = {}) => {
        const queryParams = new URLSearchParams();
        if (params && 'search' in params && params.search) queryParams.append('search', params.search);
        if (params && 'categoryId' in params && params.categoryId) queryParams.append('categoryId', params.categoryId);
        if (params && 'locationId' in params && params.locationId) queryParams.append('locationId', params.locationId);
        if (params && 'transactionTypeId' in params && params.transactionTypeId) queryParams.append('transactionTypeId', params.transactionTypeId);
        if (params && 'dropdown' in params && params.dropdown !== undefined) queryParams.append('dropdown', params.dropdown.toString());
        if (params && 'page' in params && params.page) queryParams.append('page', params.page.toString());
        if (params && 'limit' in params && params.limit) queryParams.append('limit', params.limit.toString());
        if (params && 'sortBy' in params && params.sortBy) queryParams.append('sortBy', params.sortBy);
        if (params && 'ordering' in params && params.ordering) queryParams.append('ordering', params.ordering);

        return {
          url: `suppliers/suppliers/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`,
          method: 'GET',
        };
      },
      providesTags: ['Supplier'],
    }),

    // New dropdown-specific endpoint
    getSuppliersDropdown: builder.query<SupplierPaginatedResponse, SupplierFilter | void>({
      query: (params = {}) => {
        const queryParams = new URLSearchParams();
        if (params && 'search' in params && params.search) queryParams.append('search', params.search);
        if (params && 'categoryId' in params && params.categoryId) queryParams.append('categoryId', params.categoryId);
        if (params && 'locationId' in params && params.locationId) queryParams.append('locationId', params.locationId);
        if (params && 'transactionTypeId' in params && params.transactionTypeId) queryParams.append('transactionTypeId', params.transactionTypeId);
        if (params && 'dropdown' in params && params.dropdown !== undefined) queryParams.append('dropdown', params.dropdown.toString());
        if (params && 'page' in params && params.page) queryParams.append('page', params.page.toString());
        if (params && 'limit' in params && params.limit) queryParams.append('limit', params.limit.toString());
        if (params && 'sortBy' in params && params.sortBy) queryParams.append('sortBy', params.sortBy);
        if (params && 'ordering' in params && params.ordering) queryParams.append('ordering', params.ordering);

        return {
          url: `suppliers/dropdown/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`,
          method: 'GET',
        };
      },
      providesTags: ['Supplier'],
    }),

    getSupplierById: builder.query<Supplier, string>({
      query: (id) => ({
        url: `suppliers/suppliers/${id}/`,
        method: 'GET',
      }),
      providesTags: (result, error, id) => [{ type: 'Supplier', id }],
    }),

    createSupplier: builder.mutation<Supplier, SupplierInput>({
      query: (supplier) => ({
        url: 'suppliers/suppliers/',
        method: 'POST',
        body: supplier,
      }),
      invalidatesTags: ['Supplier'],
    }),

    updateSupplier: builder.mutation<Supplier, { id: string; supplier: SupplierInput; changeReason?: string }>({
      query: ({ id, supplier, changeReason }) => ({
        url: `suppliers/suppliers/${id}/`,
        method: 'PATCH',
        body: {
          ...supplier,
          change_reason: changeReason,
        },
      }),
      invalidatesTags: (result, error, { id }) => [
        { type: 'Supplier', id },
        'Supplier',
      ],
    }),

    deleteSupplier: builder.mutation<void, string>({
      query: (id) => ({
        url: `suppliers/suppliers/${id}/`,
        method: 'DELETE',
      }),
      invalidatesTags: (result, error, id) => [
        { type: 'Supplier', id },
        'Supplier',
      ],
    }),

    getSupplierHistory: builder.query<SupplierHistoryResponse[], string>({
      query: (id) => ({
        url: `suppliers/suppliers/history?id=${id}`,
        method: 'GET',
      }),
      providesTags: (result, error, id) => [{ type: 'SupplierHistory', id }],
    }),
  }),
});

// Export hooks
export const {
  useGetSuppliersQuery,
  useGetSuppliersDropdownQuery,
  useGetSupplierByIdQuery,
  useCreateSupplierMutation,
  useUpdateSupplierMutation,
  useDeleteSupplierMutation,
  useGetSupplierHistoryQuery,
} = supplierApi;