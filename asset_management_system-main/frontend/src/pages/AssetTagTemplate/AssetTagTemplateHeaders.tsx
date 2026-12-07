import { Chip } from "@mui/material";
import { formatDate } from "@/utils/formatters";

const assetTagTemplateHeaders = [
  {
    key: "name",
    label: "Template Name",
    sortable: true,
    filter: "text",
    width: 220,
  },

  {
    key: "template_type_display",
    label: "Template Type",
    width: 160,
  },

  {
    key: "is_default",
    label: "Default",
    width: 120,
    render: (row: any) => (
      <Chip
        label={row.is_default ? "Yes" : "No"}
        color={row.is_default ? "success" : "default"}
        size="small"
      />
    ),
  },

  {
    key: "is_active",
    label: "Status",
    width: 120,
    render: (row: any) => (
      <Chip
        label={row.is_active ? "Active" : "Inactive"}
        color={row.is_active ? "success" : "error"}
        size="small"
      />
    ),
  },

  {
    key: "created_at",
    label: "Created At",
    sortable: true,
    width: 160,
    render: (row: any) => formatDate(row.created_at),
  },
];

export default assetTagTemplateHeaders;