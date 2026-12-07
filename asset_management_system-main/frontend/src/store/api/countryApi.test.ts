import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import { countryApi } from './countryApi';

// Mock data
const mockCountries = [
  {
    id: '1',
    name: 'United States',
    code: 'USA',
    isActive: true,
    createdAt: '2023-01-01T00:00:00Z',
    updatedAt: '2023-01-01T00:00:00Z'
  },
  {
    id: '2',
    name: 'Canada',
    code: 'CAN',
    isActive: true,
    createdAt: '2023-01-02T00:00:00Z',
    updatedAt: '2023-01-02T00:00:00Z'
  }
];

const mockCountry = mockCountries[0];

const mockCountryHistory = {
  id: '1',
  name: 'United States',
  changes: [
    {
      id: '1',
      fieldName: 'name',
      oldValue: 'USA',
      newValue: 'United States',
      changedAt: '2023-01-01T00:00:00Z',
      changedBy: {
        id: '1',
        username: 'admin',
        name: 'Admin User'
      },
      changeReason: 'Updated for clarity'
    }
  ]
};

// Setup MSW server
const server = setupServer(
  // GET countries
  rest.get('/api/v1/assets/countries/', (req, res, ctx) => {
    const search = req.url.searchParams.get('search');
    const isActive = req.url.searchParams.get('is_active');
    
    let result = [...mockCountries];
    
    if (search) {
      result = result.filter(country => 
        country.name.toLowerCase().includes(search.toLowerCase()) ||
        country.code.toLowerCase().includes(search.toLowerCase())
      );
    }
    
    if (isActive !== null) {
      result = result.filter(country => 
        country.isActive === (isActive === 'true')
      );
    }
    
    return res(ctx.json(result));
  }),
  
  // GET country by ID
  rest.get('/api/v1/assets/countries/:id/', (req, res, ctx) => {
    const { id } = req.params;
    const country = mockCountries.find(c => c.id === id);
    
    if (!country) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(country));
  }),
  
  // POST create country
  rest.post('/api/v1/assets/countries/', async (req, res, ctx) => {
    const newCountry = await req.json();
    
    return res(
      ctx.status(201),
      ctx.json({
        ...newCountry,
        id: '3',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString()
      })
    );
  }),
  
  // PUT update country
  rest.put('/api/v1/assets/countries/:id/', async (req, res, ctx) => {
    const { id } = req.params;
    const updatedData = await req.json();
    const country = mockCountries.find(c => c.id === id);
    
    if (!country) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    const updatedCountry = {
      ...country,
      ...updatedData,
      updatedAt: new Date().toISOString()
    };
    
    return res(ctx.json(updatedCountry));
  }),
  
  // GET country history
  rest.get('/api/v1/assets/countries/:id/history/', (req, res, ctx) => {
    const { id } = req.params;
    
    if (id !== '1') {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(mockCountryHistory));
  })
);

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [countryApi.reducerPath]: countryApi.reducer
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(countryApi.middleware)
  });
  
  setupListeners(store.dispatch);
  
  return { store };
};

// Start server before tests
beforeAll(() => server.listen());

// Reset handlers after each test
afterEach(() => server.resetHandlers());

// Close server after all tests
afterAll(() => server.close());

describe('Country API', () => {
  test('getCountries returns all countries', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(countryApi.endpoints.getCountries.initiate());
    
    expect(result.data).toEqual(mockCountries);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getCountries with filter returns filtered countries', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      countryApi.endpoints.getCountries.initiate({ search: 'united' })
    );
    
    expect(result.data).toHaveLength(1);
    expect(result.data?.[0].name).toBe('United States');
  });
  
  test('getCountryById returns the correct country', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      countryApi.endpoints.getCountryById.initiate('1')
    );
    
    expect(result.data).toEqual(mockCountry);
  });
  
  test('createCountry creates a new country', async () => {
    const { store } = setupApiStore();
    
    const newCountry = {
      name: 'Mexico',
      code: 'MEX',
      isActive: true
    };
    
    const result = await store.dispatch(
      countryApi.endpoints.createCountry.initiate(newCountry)
    );
    
    expect(result.data).toHaveProperty('id', '3');
    expect(result.data?.name).toBe('Mexico');
    expect(result.data?.code).toBe('MEX');
  });
  
  test('updateCountry updates an existing country', async () => {
    const { store } = setupApiStore();
    
    const updateData = {
      name: 'United States of America',
      updateReason: 'Updated for completeness'
    };
    
    const result = await store.dispatch(
      countryApi.endpoints.updateCountry.initiate({
        id: '1',
        country: updateData
      })
    );
    
    expect(result.data?.name).toBe('United States of America');
  });
  
  test('getCountryHistory returns the history for a country', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      countryApi.endpoints.getCountryHistory.initiate('1')
    );
    
    expect(result.data).toEqual(mockCountryHistory);
    expect(result.data?.changes).toHaveLength(1);
  });
});