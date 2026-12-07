import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { describe, expect, test } from 'vitest';
import { mockCompanies } from '../../mocks/handlers';
import { companyApi } from './companyApi';

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [companyApi.reducerPath]: companyApi.reducer,
      auth: () => ({ accessToken: 'mock-token' }) // Mock auth state
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(companyApi.middleware)
  });
  
  setupListeners(store.dispatch);
  
  return { store };
};

describe('Company API', () => {
  test('getCompanies returns all companies', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(companyApi.endpoints.getCompanies.initiate());
    
    expect(result.data).toEqual(mockCompanies);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getCompanyById returns the correct company', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      companyApi.endpoints.getCompanyById.initiate('1')
    );
    
    expect(result.data).toEqual(mockCompanies[0]);
  });
});