import MultiSelectFilter from "./MultiSelectFilter";

export interface LocationFilterProps {
  locations: Array<{
    id: string;
    name: string;
    department_code?: string;
  }>;
  selected: string[];
  onToggle: (id: string) => void;
  onClearOne: (id: string, event: React.MouseEvent) => void;
  onClearAll: (event: React.MouseEvent) => void;
  disabled?: boolean;
}

export default function LocationFilter({
  locations,
  selected,
  onToggle,
  onClearOne,
  onClearAll,
  disabled
}: LocationFilterProps) {
  return (
    <MultiSelectFilter
      label="Location"
      options={locations.map((l) => ({ id: l.id, label: l.name }))}
      selected={selected}
      onToggle={onToggle}
      onClearOne={onClearOne}
      onClearAll={onClearAll}
      disabled={disabled}
    />
  );
}
