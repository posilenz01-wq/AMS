import MultiSelectFilter from "./MultiSelectFilter";

export interface CategoryFilterProps {
  categories: Array<{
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

export default function CategoryFilter({
  categories,
  selected,
  onToggle,
  onClearOne,
  onClearAll,
  disabled
}: CategoryFilterProps) {
  return (
    <MultiSelectFilter
      label="Category"
      options={categories.map((c) => ({ id: c.id, label: c.name }))}
      selected={selected}
      onToggle={onToggle}
      onClearOne={onClearOne}
      onClearAll={onClearAll}
      disabled={disabled}
    />
  );
}
