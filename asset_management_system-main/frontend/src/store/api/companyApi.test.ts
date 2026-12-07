// import { configureStore } from '@reduxjs/toolkit';
// import { setupListeners } from '@reduxjs/toolkit/query';
// import { rest } from 'msw';
// import { setupServer } from 'msw/node';
// import { companyApi } from './companyApi';

// // Mock data
// const mockCompanies = [
//   {
//     id: '1',
//     name: 'Acme Corporation',
//     description: 'A global manufacturing company',
//     industry: '1',
//     industryDetail: {
//       id: '1',
//       name: 'Manufacturing'
//     },
//     parentCompany: null,
//     parentCompanyDetail: null,
//     isActive: true,
//     childCount: 2,
//     createdAt: '2023-01-01T00:00:00Z',
//     updatedAt: '2023-01-01T00:00:00Z'
//   },
//   {
//     id: '2',
//     name: 'Acme Subsidiaries',
//     description: 'A subsidiary of Acme Corporation',
//     industry: '1',
//     industryDetail: {
//       id: '1',
//       name: 'Manufacturing'
//     },
//     parentCompany: '1',
//     parentCompanyDetail: {
//       id: '1',
//       name: 'Acme Corporation'
//     },
//     isActive: true,
//     childCount: 0,
//     createdAt: '2023-01-02T00:00:00Z',
//     updatedAt: '2023-01-02T00:00:00Z'
//   }
// ];

// const mockCompany = mockCompanies[0];

// const mockCompanyHierarchy = [
//   {
//     id: '1',
//     name: 'Acme Corporation',
//     description: 'A global manufacturing company',
//     industry: {
//       id: '1',
//       name: 'Manufacturing'
//     },
//     isActive: true,
//     children: [
//       {
//         id: '2',
//         name: 'Acme Subsidiaries',
//         description: 'A subsidiary of Acme Corporation',
//         industry: {
//           id: '1',
//           name: 'Manufacturing'
//         },
//         isActive: true,
//         children: []
//       }
//     ]
//   }
// ];

// const mockCompanyHistory = {
//   id: '1',
//   name: 'Acme Corporation',
//   changes: [
//     {
//       id: '1',
//       fieldName: 'name',
//       oldValue: 'Acme Corp',
//       newValue: 'Acme Corporation',
//       changedAt: '2023-01-01T00:00:00Z',
//       changedBy: {
//         id: '1',
//         username: 'admin',
//         name: 'Admin User'
//       },
//       changeReason: 'Updated for clarity'
//     }
//   ]
// };

// // Setup MSW server
// const server = setupServer(
//   // GET companies
//   rest.get('/api/v1/company/companies/', (req, res, ctx) => {
//     const search = req.url.searchParams.get('search');
//     const industry = req.url.searchParams.get('industry');
//     const parentCompany = req.url.searchParams.get('parent_company');
//     const isActive = req.url.searchParams.get('is_active');
    
//     let result = [...mockCompanies];
    
//     if (search) {
//       result = result.filter(company => 
//         company.name.toLowerCase().includes(search.toLowerCase()) ||
//         (company.description && company.description.toLowerCase().includes(search.toLowerCase()))
//       );
//     }
    
//     if (industry) {
//       result = result.filter(company => company.industry === industry);
//     }
    
//     if (parentCompany !== null) {
//       if (parentCompany === 'null') {
//         result = result.filter(company => company.parentCompany === null);
//       } else if (parentCompany) {
//         result = result.filter(company => company.parentCompany === parentCompany);
//       }
//     }
    
//     if (isActive !== null) {
//       result = result.filter(company => 
//         company.isActive === (isActive === 'true')
//       );
//     }
    
//     return res(ctx.json(result));
//   }),
  
//   // GET company by ID
//   rest.get('/v1/company/companies/:id/', (req, res, ctx) => {
//     const { id } = req.params;
//     const company = mockCompanies.find(c => c.id === id);
    
//     if (!company) {
//       return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
//     }
    
//     return res(ctx.json(company));
//   }),
  
//   // POST create company
//   rest.post('/v1/company/companies/', async (req, res, ctx) => {
//     const newCompany = await req.json();
    
//     return res(
//       ctx.status(201),
//       ctx.json({
//         ...newCompany,
//         id: '3',
//         createdAt: new Date().toISOString(),
//         updatedAt: new Date().toISOString(),
//         childCount: 0
//       })
//     );
//   }),
  
//   // PUT update company
//   rest.put('/v1/company/companies/:id/', async (req, res, ctx) => {
//     const { id } = req.params;
//     const updatedData = await req.json();
//     const company = mockCompanies.find(c => c.id === id);
    
//     if (!company) {
//       return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
//     }
    
//     const updatedCompany = {
//       ...company,
//       ...updatedData,
//       updatedAt: new Date().toISOString()
//     };
    
//     return res(ctx.json(updatedCompany));
//   }),
  
//   // GET company hierarchy
//   rest.get('/v1/company/companies/hierarchy/', (req, res, ctx) => {
//     const rootCompanyId = req.url.searchParams.get('rootCompanyId');
//     const includeInactive = req.url.searchParams.get('includeInactive');
    
//     if (rootCompanyId && rootCompanyId !== '1') {
//       return res(ctx.json([]));
//     }
    
//     return res(ctx.json(mockCompanyHierarchy));
//   }),
  
//   // GET company history
//   rest.get('/v1/company/companies/:id/history/', (req, res, ctx) => {
//     const { id } = req.params;
    
//     if (id !== '1') {
//       return res(ctx.status(404), ctx.json({ detail: 'Not found' }));
//     }
    
//     return res(ctx.json(mockCompanyHistory));
//   })
// );

// // Setup store for testing
// const setupApiStore = () => {
//   const store = configureStore({
//     reducer: {
//       [companyApi.reducerPath]: companyApi.reducer
//     },
//     middleware: (getDefaultMiddleware) =>
//       getDefaultMiddleware().concat(companyApi.middleware)
//   });
  
//   setupListeners(store.dispatch);
  
//   return { store };
// };

// // Start server before tests
// beforeAll(() => server.listen());

// // Reset handlers after each test
// afterEach(() => server.resetHandlers());

// // Close server after all tests
// afterAll(() => server.close());

// describe('Company API', () => {
//   test('getCompanies returns all companies', async () => {
//     const { store } = setupApiStore();
    
//     const result = await store.dispatch(companyApi.endpoints.getCompanies.initiate());
    
//     expect(result.data).toEqual(mockCompanies);
//     expect(result.isSuccess).toBe(true);
//   });
  
//   test('getCompanies with filter returns filtered companies', async () => {
//     const { store } = setupApiStore();
    
//     const result = await store.dispatch(
//       companyApi.endpoints.getCompanies.initiate({ search: 'Subsidiaries' })
//     );
    
//     expect(result.data).toHaveLength(1);
//     expect(result.data?.[0].name).toBe('Acme Subsidiaries');
//   });
  
//   test('getCompanyById returns the correct company', async () => {
//     const { store } = setupApiStore();
    
//     const result = await store.dispatch(
//       companyApi.endpoints.getCompanyById.initiate('1')
//     );
    
//     expect(result.data).toEqual(mockCompany);
//   });
  
//   test('createCompany creates a new company', async () => {
//     const { store } = setupApiStore();
    
//     const newCompany = {
//       name: 'New Company',
//       description: 'A new company',
//       industry: '1',
//       isActive: true
//     };
    
//     const result = await store.dispatch(
//       companyApi.endpoints.createCompany.initiate(newCompany)
//     );
    
//     expect(result.data).toHaveProperty('id', '3');
//     expect(result.data?.name).toBe('New Company');
//     expect(result.data?.description).toBe('A new company');
//   });
  
//   test('updateCompany updates an existing company', async () => {
//     const { store } = setupApiStore();
    
//     const updateData = {
//       name: 'Acme Corporation Updated',
//       description: 'Updated description'
//     };
    
//     const result = await store.dispatch(
//       companyApi.endpoints.updateCompany.initiate({
//         id: '1',
//         company: updateData
//       })
//     );
    
//     expect(result.data?.name).toBe('Acme Corporation Updated');
//     expect(result.data?.description).toBe('Updated description');
//   });
  
//   test('getCompanyHierarchy returns the hierarchy', async () => {
//     const { store } = setupApiStore();
    
//     const result = await store.dispatch(
//       companyApi.endpoints.getCompanyHierarchy.initiate()
//     );
    
//     expect(result.data).toEqual(mockCompanyHierarchy);
//     expect(result.data?.[0].children).toHaveLength(1);
//   });
  
//   test('getCompanyHistory returns the history for a company', async () => {
//     const { store } = setupApiStore();
    
//     const result = await store.dispatch(
//       companyApi.endpoints.getCompanyHistory.initiate('1')
//     );
    
//     expect(result.data).toEqual(mockCompanyHistory);
//     expect(result.data?.changes).toHaveLength(1);
//   });
// });