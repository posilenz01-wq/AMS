import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import { siteApi } from './siteApi';

// Mock data
const mockSites = [
  {
    id: '1',
    name: 'Headquarters',
    company: '1',
    companyDetail: {
      id: '1',
      name: 'Acme Corporation'
    },
    addressLine1: '123 Main St',
    addressLine2: 'Suite 100',
    city: 'San Francisco',
    zipCode: '94105',
    state: '1',
    stateDetail: {
      id: '1',
      name: 'California',
      code: 'CA'
    },
    country: '1',
    countryDetail: {
      id: '1',
      name: 'United States',
      code: 'US'
    },
    isActive: true,
    locationCount: 5,
    createdAt: '2023-01-01T00:00:00Z',
    updatedAt: '2023-01-01T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  },
  {
    id: '2',
    name: 'Branch Office',
    company: '1',
    companyDetail: {
      id: '1',
      name: 'Acme Corporation'
    },
    addressLine1: '456 Market St',
    addressLine2: null,
    city: 'New York',
    zipCode: '10001',
    state: '2',
    stateDetail: {
      id: '2',
      name: 'New York',
      code: 'NY'
    },
    country: '1',
    countryDetail: {
      id: '1',
      name: 'United States',
      code: 'US'
    },
    isActive: true,
    locationCount: 3,
    createdAt: '2023-01-02T00:00:00Z',
    updatedAt: '2023-01-02T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  },
  {
    id: '3',
    name: 'International Office',
    company: '2',
    companyDetail: {
      id: '2',
      name: 'Acme International'
    },
    addressLine1: '789 Queen St',
    addressLine2: null,
    city: 'Toronto',
    zipCode: 'M5V 2A8',
    state: '3',
    stateDetail: {
      id: '3',
      name: 'Ontario',
      code: 'ON'
    },
    country: '2',
    countryDetail: {
      id: '2',
      name: 'Canada',
      code: 'CA'
    },
    isActive: true,
    locationCount: 2,
    createdAt: '2023-01-03T00:00:00Z',
    updatedAt: '2023-01-03T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  }
];

const mockSite = mockSites[0];

// Setup MSW server
const server = setupServer(
  // GET sites
  rest.get('/api/v1/assets/sites/', (req, res, ctx) => {
    const search = req.url.searchParams.get('search');
    const company = req.url.searchParams.get('company');
    const country = req.url.searchParams.get('country');
    const state = req.url.searchParams.get('state');
    const isActive = req.url.searchParams.get('isActive');
    
    let result = [...mockSites];
    
    if (search) {
      result = result.filter(site => 
        site.name.toLowerCase().includes(search.toLowerCase()) ||
        site.city.toLowerCase().includes(search.toLowerCase())
      );
    }
    
    if (company) {
      result = result.filter(site => site.company === company);
    }
    
    if (country) {
      result = result.filter(site => site.country === country);
    }
    
    if (state) {
      result = result.filter(site => site.state === state);
    }
    
    if (isActive !== null) {
      result = result.filter(site => 
        site.isActive === (isActive === 'true')
      );
    }
    
    return res(ctx.json(result));
  }),
  
  // GET site by ID
  rest.get('/api/v1/assets/sites/:id/', (req, res, ctx) => {
    const { id } = req.params;
    const site = mockSites.find(s => s.id === id);
    
    if (!site) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(site));
  }),
  
  // POST create site
  rest.post('/api/v1/assets/sites/', async (req, res, ctx) => {
    const newSite = await req.json();
    
    return res(
      ctx.status(201),
      ctx.json({
        ...newSite,
        id: '4',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        locationCount: 0,
        createdBy: {
          id: '1',
          name: 'Admin User'
        }
      })
    );
  }),
  
  // PUT update site
  rest.put('/api/v1/assets/sites/:id/', async (req, res, ctx) => {
    const { id } = req.params;
    const updatedData = await req.json();
    const site = mockSites.find(s => s.id === id);
    
    if (!site) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    const updatedSite = {
      ...site,
      ...updatedData,
      updatedAt: new Date().toISOString()
    };
    
    return res(ctx.json(updatedSite));
  })
);

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [siteApi.reducerPath]: siteApi.reducer
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(siteApi.middleware)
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

describe('Site API', () => {
  test('getSites returns all sites', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(siteApi.endpoints.getSites.initiate());
    
    expect(result.data).toEqual(mockSites);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getSites with filter returns filtered sites', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      siteApi.endpoints.getSites.initiate({ companyId: '1' })
    );
    
    expect(result.data).toHaveLength(2);
    expect(result.data?.[0].companyDetail.name).toBe('Acme Corporation');
  });
  
  test('getSiteById returns the correct site', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      siteApi.endpoints.getSiteById.initiate('1')
    );
    
    expect(result.data).toEqual(mockSite);
  });
  
  test('createSite creates a new site', async () => {
    const { store } = setupApiStore();
    
    const newSite = {
      name: 'New Site',
      company: '1',
      addressLine1: '789 New St',
      city: 'Chicago',
      zipCode: '60601',
      state: '4',
      country: '1',
      isActive: true
    };
    
    const result = await store.dispatch(
      siteApi.endpoints.createSite.initiate(newSite)
    );
    
    expect(result.data).toHaveProperty('id', '4');
    expect(result.data?.name).toBe('New Site');
    expect(result.data?.city).toBe('Chicago');
  });
  
  test('updateSite updates an existing site', async () => {
    const { store } = setupApiStore();
    
    const updateData = {
      name: 'Updated Headquarters',
      addressLine1: '123 Updated St'
    };
    
    const result = await store.dispatch(
      siteApi.endpoints.updateSite.initiate({
        id: '1',
        site: updateData
      })
    );
    
    expect(result.data?.name).toBe('Updated Headquarters');
    expect(result.data?.addressLine1).toBe('123 Updated St');
  });
});