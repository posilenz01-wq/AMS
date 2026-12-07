import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { describe, expect, test } from 'vitest';
import { mockCountries } from '../../mocks/handlers';
import { countryApi } from './countryApi';

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [countryApi.reducerPath]: countryApi.reducer,
      auth: () => ({ accessToken: 'mock-token' }) // Mock auth state
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(countryApi.middleware)
  });
  
  setupListeners(store.dispatch);
  
  return { store };
};

describe('Country API', () => {
  test('getCountries returns all countries', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(countryApi.endpoints.getCountries.initiate());
    
    expect(result.data).toEqual(mockCountries);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getCountryById returns the correct country', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      countryApi.endpoints.getCountryById.initiate('1')
    );
    
    expect(result.data).toEqual(mockCountries[0]);
  });
});