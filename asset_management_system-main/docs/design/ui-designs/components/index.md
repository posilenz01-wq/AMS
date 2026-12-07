# Asset Lifecycle Management Components

## Component List

- [Asset Card](asset-card.html)
- [Button](button.html)
- [Card](card.html)
- [Header](header.html)
- [Sidebar](sidebar.html)
- [Stats Card](stats-card.html)
- [Status Badge](status-badge.html)

This document outlines the reusable components used in the Asset Lifecycle Management feature UI.

## Layout Components

### Header
- **Tailwind Classes**: `flex items-center justify-between p-4 bg-white shadow-sm border-b border-gray-200`
- **React Props**: `title` (string), `user` (object)

### Sidebar
- **Tailwind Classes**: `w-64 bg-gray-800 text-white h-screen fixed left-0 top-0 overflow-y-auto transition-all duration-300`
- **React Props**: `menuItems` (array), `activeItem` (string), `collapsed` (boolean)

### PageContainer
- **Tailwind Classes**: `ml-64 p-6 bg-gray-50 min-h-screen`
- **React Props**: `children` (node), `sidebarCollapsed` (boolean)

### Card
- **Tailwind Classes**: `bg-white rounded-lg shadow-md overflow-hidden`
- **React Props**: `title` (string), `children` (node), `className` (string)

## UI Components

### StatusBadge
- **Tailwind Classes**: `px-2 py-1 rounded-full text-xs font-medium`
- **React Props**: `status` (string), `className` (string)

### Button
- **Tailwind Classes**: `px-4 py-2 rounded-md font-medium focus:outline-none focus:ring-2 focus:ring-offset-2 transition-colors`
- **React Props**: `variant` (string), `size` (string), `children` (node), `onClick` (function), `disabled` (boolean), `className` (string)

### IconButton
- **Tailwind Classes**: `p-2 rounded-full focus:outline-none focus:ring-2 focus:ring-offset-2 transition-colors`
- **React Props**: `icon` (string), `variant` (string), `onClick` (function), `disabled` (boolean), `className` (string)

### SearchBar
- **Tailwind Classes**: `flex items-center bg-gray-100 rounded-lg px-3 py-2 focus-within:ring-2 focus-within:ring-blue-500 focus-within:bg-white transition-all`
- **React Props**: `placeholder` (string), `value` (string), `onChange` (function), `onSearch` (function)

### Tabs
- **Tailwind Classes**: `flex border-b border-gray-200`
- **React Props**: `tabs` (array), `activeTab` (string), `onTabChange` (function)

### TabPanel
- **Tailwind Classes**: `py-4`
- **React Props**: `id` (string), `activeTab` (string), `children` (node)

## Data Display Components

### AssetCard
- **Tailwind Classes**: `bg-white rounded-lg shadow-md overflow-hidden border border-gray-200 hover:shadow-lg transition-shadow`
- **React Props**: `asset` (object), `onClick` (function)

### AssetTable
- **Tailwind Classes**: `min-w-full divide-y divide-gray-200`
- **React Props**: `assets` (array), `columns` (array), `onRowClick` (function), `sortable` (boolean), `sortBy` (string), `sortDirection` (string), `onSort` (function)

### StatsCard
- **Tailwind Classes**: `bg-white rounded-lg shadow-md p-4 border-l-4`
- **React Props**: `title` (string), `value` (string/number), `icon` (string), `change` (number), `changeType` (string), `color` (string)

### Timeline
- **Tailwind Classes**: `relative border-l-2 border-gray-200 ml-3 pl-6 py-2`
- **React Props**: `events` (array)

### TimelineEvent
- **Tailwind Classes**: `mb-6 relative`
- **React Props**: `event` (object), `isLast` (boolean)

## Form Components

### FormGroup
- **Tailwind Classes**: `mb-4`
- **React Props**: `label` (string), `htmlFor` (string), `error` (string), `children` (node)

### Input
- **Tailwind Classes**: `w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500`
- **React Props**: `type` (string), `id` (string), `name` (string), `value` (string), `onChange` (function), `placeholder` (string), `disabled` (boolean), `error` (boolean)

### Select
- **Tailwind Classes**: `w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white`
- **React Props**: `id` (string), `name` (string), `value` (string), `onChange` (function), `options` (array), `placeholder` (string), `disabled` (boolean), `error` (boolean)

### Checkbox
- **Tailwind Classes**: `h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded`
- **React Props**: `id` (string), `name` (string), `checked` (boolean), `onChange` (function), `label` (string), `disabled` (boolean)

### DatePicker
- **Tailwind Classes**: `w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500`
- **React Props**: `id` (string), `name` (string), `value` (string), `onChange` (function), `disabled` (boolean), `error` (boolean)

### FileUpload
- **Tailwind Classes**: `border-2 border-dashed border-gray-300 rounded-md p-6 flex flex-col items-center justify-center hover:border-blue-500 transition-colors`
- **React Props**: `id` (string), `name` (string), `onChange` (function), `multiple` (boolean), `accept` (string), `files` (array), `onRemove` (function)

## Chart Components

### BarChart
- **Tailwind Classes**: `w-full h-64`
- **React Props**: `data` (array), `xKey` (string), `yKey` (string), `color` (string), `title` (string)

### PieChart
- **Tailwind Classes**: `w-full h-64`
- **React Props**: `data` (array), `nameKey` (string), `valueKey` (string), `colors` (array), `title` (string)

### LineChart
- **Tailwind Classes**: `w-full h-64`
- **React Props**: `data` (array), `xKey` (string), `yKey` (string), `color` (string), `title` (string)