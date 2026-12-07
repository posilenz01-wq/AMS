import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import { stateApi } from './stateApi';

// Mock data
const mockStates = [
  {
    id: '1',
    name: 'California',
    code: 'CA',
    country: '1',
    countryDetail: {
      id: '1',
      name: 'United States',
      code: 'US'
    },
    isActive: true,
    createdAt: '2023-01-01T00:00:00Z',
    updatedAt: '2023-01-01T00:00:00Z'
  },
  {
    id: '2',
    name: 'New York',
    code: 'NY',
    country: '1',
    countryDetail: {
      id: '1',
      name: 'United States',
      code: 'US'
    },
    isActive: true,
    createdAt: '2023-01-02T00:00:00Z',
    updatedAt: '2023-01-02T00:00:00Z'
  },
  {
    id: '3',
    name: 'Ontario',
    code: 'ON',
    country: '2',
    countryDetail: {
      id: '2',
      name: 'Canada',
      code: 'CA'
    },
    isActive: true,
    createdAt: '2023-01-03T00:00:00Z',
    updatedAt: '2023-01-03T00:00:00Z'
  }
];

const mockState = mockStates[0];

const mockStateHistory = {
  id: '1',
  name: 'California',
  changes: [
    {
      id: '1',
      fieldName: 'name',
      oldValue: 'Calif',
      newValue: 'California',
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
  // GET states
  rest.get('/api/v1/assets/states/', (req, res, ctx) => {
    const search = req.url.searchParams.get('search');
    const country = req.url.searchParams.get('country');
    const isActive = req.url.searchParams.get('is_active');
    
    let result = [...mockStates];
    
    if (search) {
      result = result.filter(state => 
        state.name.toLowerCase().includes(search.toLowerCase()) ||
        state.code.toLowerCase().includes(search.toLowerCase())
      );
    }
    
    if (country) {
      result = result.filter(state => state.country === country);
    }
    
    if (isActive !== null) {
      result = result.filter(state => 
        state.isActive === (isActive === 'true')
      );
    }
    
    return res(ctx.json(result));
  }),
  
  // GET state by ID
  rest.get('/api/v1/assets/states/:id/', (req, res, ctx) => {
    const { id } = req.params;
    const state = mockStates.find(s => s.id === id);
    
    if (!state) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(state));
  }),
  
  // POST create state
  rest.post('/api/v1/assets/states/', async (req, res, ctx) => {
    const newState = await req.json();
    
    return res(
      ctx.status(201),
      ctx.json({
        ...newState,
        id: '4',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString()
      })
    );
  }),
  
  // PUT update state
  rest.put('/api/v1/assets/states/:id/', async (req, res, ctx) => {
    const { id } = req.params;
    const updatedData = await req.json();
    const state = mockStates.find(s => s.id === id);
    
    if (!state) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    const updatedState = {
      ...state,
      ...updatedData,
      updatedAt: new Date().toISOString()
    };
    
    return res(ctx.json(updatedState));
  }),
  
  // GET state history
  rest.get('/api/v1/assets/states/:id/history/', (req, res, ctx) => {
    const { id } = req.params;
    
    if (id !== '1') {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(mockStateHistory));
  })
);

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [stateApi.reducerPath]: stateApi.reducer
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(stateApi.middleware)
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

describe('State API', () => {
  test('getStates returns all states', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(stateApi.endpoints.getStates.initiate());
    
    expect(result.data).toEqual(mockStates);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getStates with filter returns filtered states', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      stateApi.endpoints.getStates.initiate({ countryId: '1' })
    );
    
    expect(result.data).toHaveLength(2);
    expect(result.data?.[0].country_detail.name).toBe('United States');
  });
  
  test('getStateById returns the correct state', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      stateApi.endpoints.getStateById.initiate('1')
    );
    
    expect(result.data).toEqual(mockState);
  });
  
  test('createState creates a new state', async () => {
    const { store } = setupApiStore();
    
    const newState = {
      name: 'Texas',
      code: 'TX',
      country: '1',
      isActive: true
    };
    
    const result = await store.dispatch(
      stateApi.endpoints.createState.initiate(newState)
    );
    
    expect(result.data).toHaveProperty('id', '4');
    expect(result.data?.name).toBe('Texas');
    expect(result.data?.code).toBe('TX');
  });
  
  test('updateState updates an existing state', async () => {
    const { store } = setupApiStore();
    
    const updateData = {
      name: 'California Updated',
      code: 'CAL'
    };
    
    const result = await store.dispatch(
      stateApi.endpoints.updateState.initiate({
        id: '1',
        state: updateData
      })
    );
    
    expect(result.data?.name).toBe('California Updated');
    expect(result.data?.code).toBe('CAL');
  });
  
  test('getStateHistory returns the history for a state', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      stateApi.endpoints.getStateHistory.initiate('1')
    );
    
    expect(result.data).toEqual(mockStateHistory);
    expect(result.data?.changes).toHaveLength(1);
  });
});