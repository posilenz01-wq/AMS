import { Box, Chip, FormControl, IconButton, InputLabel, MenuItem, Select } from "@mui/material";
import ClearIcon from "@mui/icons-material/Clear";

export interface MultiSelectOption {
  id: string;
  label: string;
}

export interface MultiSelectFilterProps {
  label: string;
  options: MultiSelectOption[];
  selected: string[];
  onToggle: (id: string) => void;
  onClearOne: (id: string, event: React.MouseEvent) => void;
  onClearAll: (event: React.MouseEvent) => void;
  disabled?: boolean;
}


export default function MultiSelectFilter({
  label,
  options,
  selected,
  onToggle,
  onClearOne,
  onClearAll,
  disabled = false
}: MultiSelectFilterProps) {

  return (
    <FormControl sx={{ minWidth: 200 }}>
      <InputLabel shrink={selected.length > 0}>{label}</InputLabel>

      <Select
        multiple
        value={selected}
        label={label}
        disabled={disabled}
        displayEmpty
        MenuProps={{
          disableScrollLock: true,
          PaperProps: {
            sx: {
              maxHeight: 300,
              "& .MuiMenuItem-root": { py: 1 }
            }
          }
        }}
        renderValue={(selectedIds) => (
        <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap" }}>
            {selectedIds.map((id) => (
            <Chip
                key={id}
                label={options.find((x) => x.id === id)?.label || id}
                size="small"
                onMouseDown={(e) => e.stopPropagation()}
                onDelete={(e) => {
                e.stopPropagation();
                onClearOne(id, e);
                }}
            />
            ))}

            {selectedIds.length > 0 && (
            <IconButton
                size="small"
                sx={{ p: 0.5 }}
                onMouseDown={(e) => e.stopPropagation()}
                onClick={(e) => {
                e.stopPropagation();
                onClearAll(e);
                }}
            >
                <ClearIcon fontSize="small" />
            </IconButton>
            )}
        </Box>
        )}
        sx={{
          height: 40,
          "& .MuiSelect-select": {
            height: "40px !important",
            display: "flex",
            alignItems: "center",
          }
        }}
      >
        {options.map((opt) => (
          <MenuItem
            key={opt.id}
            value={opt.id}
            onClick={() => onToggle(opt.id)}
            selected={selected.includes(opt.id)}
          >
            {opt.label}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
}
