# Redux Store Updates

This document provides detailed implementation guidance for updating the Redux store to integrate the new userApi.

## Store Configuration Updates

Update the store configuration in `frontend/src/store/index.ts` to include the userApi reducer and middleware.

### Import the userApi

```typescript
// Add this import
import { userApi } from './api/userApi';
```

### Update the Root Reducer

```typescript
// Add the userApi reducer to the root reducer
const rootReducer = combineReducers({
  // Existing reducers
  auth: authReducer,
  theme: themeReducer,
  // ... other reducers
  
  // Add the userApi reducer
  [userApi.reducerPath]: userApi.reducer,
  
  // If organizationApi is already added, it would look like:
  [organizationApi.reducerPath]: organizationApi.reducer,
});
```

### Update the Middleware

```typescript
// Add the userApi middleware to the store middleware
const store = configureStore({
  reducer: rootReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // Add any serializable check options if needed
      },
    }).concat(
      // Existing middleware
      logger,
      
      // Add the userApi middleware
      userApi.middleware,
      
      // If organizationApi middleware is already added, it would look like:
      organizationApi.middleware,
    ),
});
```

## RootState Type Updates

Update the RootState type to include the userApi state:

```typescript
// Update the RootState type
export type RootState = {
  // Existing state types
  auth: AuthState;
  theme: ThemeState;
  // ... other state types
  
  // Add the userApi state
  [userApi.reducerPath]: ReturnType<typeof userApi.reducer>;
  
  // If organizationApi state is already added, it would look like:
  [organizationApi.reducerPath]: ReturnType<typeof organizationApi.reducer>;
};
```

## Setup API Listeners

If you have a setupListeners call for RTK Query, make sure to include it:

```typescript
// Setup listeners for RTK Query
// This enables refetchOnFocus and other features
setupListeners(store.dispatch);
```

## Example of Complete Store Configuration

Here's an example of how the complete store configuration might look after the updates:

```typescript
import { configureStore, combineReducers } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import logger from 'redux-logger';

// Import reducers
import authReducer from './slices/authSlice';
import themeReducer from './slices/themeSlice';

// Import APIs
import { organizationApi } from './api/organizationApi';
import { userApi } from './api/userApi';

// Combine reducers
const rootReducer = combineReducers({
  auth: authReducer,
  theme: themeReducer,
  [organizationApi.reducerPath]: organizationApi.reducer,
  [userApi.reducerPath]: userApi.reducer,
});

// Configure store
export const store = configureStore({
  reducer: rootReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // Ignore these action types
        ignoredActions: ['persist/PERSIST'],
      },
    }).concat(
      logger,
      organizationApi.middleware,
      userApi.middleware,
    ),
});

// Setup listeners for RTK Query
setupListeners(store.dispatch);

// Export types
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

export default store;