import MultiSelectFilter from "./MultiSelectFilter";

export interface DepartmentFilterProps {
  departments: Array<{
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

export default function DepartmentFilter({
  departments,
  selected,
  onToggle,
  onClearOne,
  onClearAll,
  disabled
}: DepartmentFilterProps) {
  return (
    <MultiSelectFilter
      label="Department"
      options={departments.map((d) => ({
        id: d.id,
        label: d.department_code ? `${d.name} (${d.department_code})` : d.name
      }))}
      selected={selected}
      onToggle={onToggle}
      onClearOne={onClearOne}
      onClearAll={onClearAll}
      disabled={disabled}
    />
  );
}
