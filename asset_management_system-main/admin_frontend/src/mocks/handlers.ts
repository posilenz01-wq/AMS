// import { http, HttpResponse } from 'msw';

// // Mock data for companies
// export const mockCompanies = [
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

// // Mock data for countries
// export const mockCountries = [
//   {
//     id: '1',
//     name: 'United States',
//     code: 'USA',
//     isActive: true,
//     createdAt: '2023-01-01T00:00:00Z',
//     updatedAt: '2023-01-01T00:00:00Z'
//   },
//   {
//     id: '2',
//     name: 'Canada',
//     code: 'CAN',
//     isActive: true,
//     createdAt: '2023-01-02T00:00:00Z',
//     updatedAt: '2023-01-02T00:00:00Z'
//   }
// ];

// // Define handlers
// export const handlers = [
//   // Company handlers
//   http.get('/api/v1/company/companies/', () => {
//     return HttpResponse.json(mockCompanies);
//   }),
  
//   http.get('/api/v1/company/companies/:id/', ({ params }) => {
//     const { id } = params;
//     const company = mockCompanies.find(c => c.id === id);
    
//     if (!company) {
//       return new HttpResponse(
//         JSON.stringify({ detail: 'Not found' }),
//         { status: 404 }
//       );
//     }
    
//     return HttpResponse.json(company);
//   }),
  
//   // Country handlers
//   http.get('/api/v1/assets/countries/', () => {
//     return HttpResponse.json(mockCountries);
//   }),
  
//   http.get('/api/v1/assets/countries/:id/', ({ params }) => {
//     const { id } = params;
//     const country = mockCountries.find(c => c.id === id);
    
//     if (!country) {
//       return new HttpResponse(
//         JSON.stringify({ detail: 'Not found' }),
//         { status: 404 }
//       );
//     }
    
//     return HttpResponse.json(country);
//   }),
// ];

// No mock handlers are enabled yet (everything above is commented out), but
// `server.ts` spreads this export, so it must exist as an iterable.
export const handlers = [];
