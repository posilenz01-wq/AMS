import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import { locationApi } from './locationApi';

// Mock data
const mockLocations = [
  {
    id: '1',
    name: 'Main Building',
    site: '1',
    siteDetail: {
      id: '1',
      name: 'Headquarters'
    },
    locationType: 'Building',
    description: 'Main office building',
    parentLocation: null,
    parentLocationDetail: null,
    location_hierarchy: '/1/',
    isActive: true,
    childCount: 2,
    assetCount: 5,
    createdAt: '2023-01-01T00:00:00Z',
    updatedAt: '2023-01-01T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  },
  {
    id: '2',
    name: 'First Floor',
    site: '1',
    siteDetail: {
      id: '1',
      name: 'Headquarters'
    },
    locationType: 'Floor',
    description: 'First floor of main building',
    parentLocation: '1',
    parentLocationDetail: {
      id: '1',
      name: 'Main Building',
      locationType: 'Building'
    },
    location_hierarchy: '/1/2/',
    isActive: true,
    childCount: 1,
    assetCount: 3,
    createdAt: '2023-01-02T00:00:00Z',
    updatedAt: '2023-01-02T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  },
  {
    id: '3',
    name: 'Conference Room',
    site: '1',
    siteDetail: {
      id: '1',
      name: 'Headquarters'
    },
    locationType: 'Room',
    description: 'Main conference room',
    parentLocation: '2',
    parentLocationDetail: {
      id: '2',
      name: 'First Floor',
      locationType: 'Floor'
    },
    location_hierarchy: '/1/2/3/',
    isActive: true,
    childCount: 0,
    assetCount: 2,
    createdAt: '2023-01-03T00:00:00Z',
    updatedAt: '2023-01-03T00:00:00Z',
    createdBy: {
      id: '1',
      name: 'Admin User'
    }
  }
];

const mockLocation = mockLocations[0];

const mockLocationHierarchy = [
  {
    id: '1',
    name: 'Main Building',
    site: '1',
    siteDetail: {
      id: '1',
      name: 'Headquarters'
    },
    locationType: 'Building',
    description: 'Main office building',
    isActive: true,
    children: [
      {
        id: '2',
        name: 'First Floor',
        site: '1',
        siteDetail: {
          id: '1',
          name: 'Headquarters'
        },
        locationType: 'Floor',
        description: 'First floor of main building',
        isActive: true,
        children: [
          {
            id: '3',
            name: 'Conference Room',
            site: '1',
            siteDetail: {
              id: '1',
              name: 'Headquarters'
            },
            locationType: 'Room',
            description: 'Main conference room',
            isActive: true,
            children: []
          }
        ]
      }
    ]
  }
];

const mockAssets = [
  {
    id: '1',
    name: 'Projector',
    category: 'Electronics',
    location: '3',
    status: 'active',
    purchase_date: '2022-01-01',
    cost: 1000
  },
  {
    id: '2',
    name: 'Conference Table',
    category: 'Furniture',
    location: '3',
    status: 'active',
    purchase_date: '2022-01-01',
    cost: 2000
  }
];

// Setup MSW server
const server = setupServer(
  // GET locations
  rest.get('/api/v1/assets/locations/', (req, res, ctx) => {
    const siteId = req.url.searchParams.get('site_id');
    const search = req.url.searchParams.get('search');
    const locationType = req.url.searchParams.get('location_type');
    const parentLocationId = req.url.searchParams.get('parent_location_id');
    const isActive = req.url.searchParams.get('is_active');
    
    let result = [...mockLocations];
    
    if (siteId) {
      result = result.filter(location => location.site === siteId);
    }
    
    if (search) {
      result = result.filter(location => 
        location.name.toLowerCase().includes(search.toLowerCase()) ||
        (location.description && location.description.toLowerCase().includes(search.toLowerCase()))
      );
    }
    
    if (locationType) {
      result = result.filter(location => location.locationType === locationType);
    }
    
    if (parentLocationId) {
      result = result.filter(location => location.parentLocation === parentLocationId);
    }
    
    if (isActive !== null) {
      result = result.filter(location => 
        location.isActive === (isActive === 'true')
      );
    }
    
    return res(ctx.json(result));
  }),
  
  // GET location by ID
  rest.get('/api/v1/assets/locations/:id/', (req, res, ctx) => {
    const { id } = req.params;
    const location = mockLocations.find(l => l.id === id);
    
    if (!location) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    return res(ctx.json(location));
  }),
  
  // POST create location
  rest.post('/api/v1/assets/locations/', async (req, res, ctx) => {
    const newLocation = await req.json();
    
    return res(
      ctx.status(201),
      ctx.json({
        ...newLocation,
        id: '4',
        location_hierarchy: newLocation.parentLocation ? `/1/${newLocation.parentLocation}/4/` : '/1/4/',
        childCount: 0,
        assetCount: 0,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        createdBy: {
          id: '1',
          name: 'Admin User'
        }
      })
    );
  }),
  
  // PUT update location
  rest.put('/api/v1/assets/locations/:id/', async (req, res, ctx) => {
    const { id } = req.params;
    const updatedData = await req.json();
    const location = mockLocations.find(l => l.id === id);
    
    if (!location) {
      return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
    }
    
    const updatedLocation = {
      ...location,
      ...updatedData,
      updatedAt: new Date().toISOString()
    };
    
    return res(ctx.json(updatedLocation));
  }),
  
  // GET location hierarchy
  rest.get('/api/v1/assets/locations/hierarchy/', (req, res, ctx) => {
    const siteId = req.url.searchParams.get('siteId');
    const rootLocationId = req.url.searchParams.get('rootLocationId');
    const includeInactive = req.url.searchParams.get('includeInactive');
    
    if (siteId !== '1') {
      return res(ctx.json([]));
    }
    
    if (rootLocationId && rootLocationId !== '1') {
      const findNode = (nodes, id) => {
        for (const node of nodes) {
          if (node.id === id) {
            return [node];
          }
          const found = findNode(node.children, id);
          if (found.length > 0) {
            return found;
          }
        }
        return [];
      };
      
      return res(ctx.json(findNode(mockLocationHierarchy, rootLocationId)));
    }
    
    return res(ctx.json(mockLocationHierarchy));
  }),
  
  // GET location assets
  rest.get('/api/v1/assets/locations/:id/assets/', (req, res, ctx) => {
    const { id } = req.params;
    
    if (id !== '3') {
      return res(ctx.json([]));
    }
    
    return res(ctx.json(mockAssets));
  }),
  
  // GET locations by hierarchy
  rest.get('/api/v1/assets/locations/by-hierarchy/', (req, res, ctx) => {
    const hierarchyPath = req.url.searchParams.get('hierarchyPath');
    
    if (!hierarchyPath) {
      return res(ctx.json([]));
    }
    
    const result = mockLocations.filter(location => 
      location.location_hierarchy && location.location_hierarchy.startsWith(hierarchyPath)
    );
    
    return res(ctx.json(result));
  })
);

// Setup store for testing
const setupApiStore = () => {
  const store = configureStore({
    reducer: {
      [locationApi.reducerPath]: locationApi.reducer
    },
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware().concat(locationApi.middleware)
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

describe('Location API', () => {
  test('getLocations returns locations for a site', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocations.initiate({ siteId: '1' })
    );
    
    expect(result.data).toEqual(mockLocations);
    expect(result.isSuccess).toBe(true);
  });
  
  test('getLocations with filter returns filtered locations', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocations.initiate({ 
        siteId: '1',
        locationType: 'Room'
      })
    );
    
    expect(result.data).toHaveLength(1);
    expect(result.data?.[0].name).toBe('Conference Room');
  });
  
  test('getAllLocations returns all locations', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getAllLocations.initiate()
    );
    
    expect(result.data).toEqual(mockLocations);
  });
  
  test('getLocationById returns the correct location', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocationById.initiate('1')
    );
    
    expect(result.data).toEqual(mockLocation);
  });
  
  test('createLocation creates a new location', async () => {
    const { store } = setupApiStore();
    
    const newLocation = {
      name: 'New Location',
      site: '1',
      locationType: 'Room',
      description: 'A new location',
      parentLocation: '2',
      isActive: true
    };
    
    const result = await store.dispatch(
      locationApi.endpoints.createLocation.initiate(newLocation)
    );
    
    expect(result.data).toHaveProperty('id', '4');
    expect(result.data?.name).toBe('New Location');
    expect(result.data?.locationType).toBe('Room');
  });
  
  test('updateLocation updates an existing location', async () => {
    const { store } = setupApiStore();
    
    const updateData = {
      name: 'Updated Building',
      description: 'Updated description'
    };
    
    const result = await store.dispatch(
      locationApi.endpoints.updateLocation.initiate({
        id: '1',
        location: updateData
      })
    );
    
    expect(result.data?.name).toBe('Updated Building');
    expect(result.data?.description).toBe('Updated description');
  });
  
  test('getLocationHierarchy returns the hierarchy for a site', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocationHierarchy.initiate({
        siteId: '1'
      })
    );
    
    expect(result.data).toEqual(mockLocationHierarchy);
    expect(result.data?.[0].children).toHaveLength(1);
    expect(result.data?.[0].children[0].children).toHaveLength(1);
  });
  
  test('getLocationAssets returns assets for a location', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocationAssets.initiate('3')
    );
    
    expect(result.data).toEqual(mockAssets);
    expect(result.data).toHaveLength(2);
  });
  
  test('getLocationsByHierarchy returns locations by hierarchy path', async () => {
    const { store } = setupApiStore();
    
    const result = await store.dispatch(
      locationApi.endpoints.getLocationsByHierarchy.initiate({
        hierarchyPath: '/1/2/'
      })
    );
    
    expect(result.data).toHaveLength(2);
    expect(result.data?.[0].name).toBe('First Floor');
    expect(result.data?.[1].name).toBe('Conference Room');
  });
});