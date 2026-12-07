# Asset Management System Frontend


This is the frontend application for the Asset Management System, built with React, TypeScript, and Material-UI.

## Getting Started

### Prerequisites

- Node.js (v14 or later)
- npm or yarn

### Installation.

1. Clone the repository
2. Navigate to the frontend directory
3. Install dependencies:

```bash
npm install
# or
yarn install
```

### Development

To start the development server:

```bash
npm run dev
# or
yarn dev
```

The application will be available at http://localhost:5173.

### Building for Production

To build the application for production:

```bash
npm run build
# or
yarn build
```

## Project Structure

The project follows a feature-based organization:

```
frontend/
├── public/                  # Static assets
├── src/
│   ├── assets/              # Images, fonts, etc.
│   ├── components/          # Reusable UI components
│   │   ├── common/          # Common components (buttons, inputs, etc.)
│   │   ├── layout/          # Layout components (header, sidebar, etc.)
│   │   └── features/        # Feature-specific components
│   ├── hooks/               # Custom React hooks
│   ├── pages/               # Page components
│   ├── services/            # API services
│   ├── store/               # Redux store configuration
│   │   ├── slices/          # Redux slices
│   │   └── api/             # RTK Query API definitions
│   ├── types/               # TypeScript type definitions
│   ├── utils/               # Utility functions
│   ├── theme/               # Theme configuration
│   ├── App.tsx              # Main App component
│   ├── main.tsx             # Entry point
│   └── routes.tsx           # Route definitions
├── tests/                   # Test files
├── .eslintrc.js             # ESLint configuration
├── .prettierrc              # Prettier configuration
├── tsconfig.json            # TypeScript configuration
├── vite.config.ts           # Vite configuration
└── package.json             # Dependencies and scripts
```

## Features

- **Authentication**: User login and authentication
- **Asset Management**: Create, view, edit, and delete assets
- **Dashboard**: Overview of asset statistics
- **Responsive Design**: Works on desktop and mobile devices
- **Theme Customization**: Light and dark mode support

## Technologies Used

- **React**: UI library
- **TypeScript**: Type-safe JavaScript
- **Material-UI**: UI component library
- **Redux Toolkit**: State management
- **RTK Query**: Data fetching and caching
- **React Router**: Routing
- **React Hook Form**: Form handling and validation
- **Vite**: Build tool

## Best Practices

- **Component Structure**: Each component has its own directory with index.ts for easy imports
- **Type Safety**: TypeScript is used throughout the application
- **State Management**: Redux for global state, local state for component-specific state
- **Code Splitting**: Lazy loading for better performance
- **Error Handling**: Proper error boundaries and error states
- **Accessibility**: ARIA attributes and keyboard navigation
FE: Minor update - version 1.0.1

.

Trigger on-prem frontend rebuild for Authentik provider config.

Trigger rebuild after Authentik authority/client ID update.

Trigger on-prem frontend rebuild 2026-07-08T08:10:21.1282737+05:30

## Deployment Note

- Documentation update to trigger frontend image rebuild for CI validation.
.
