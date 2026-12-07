import { useAuth0 } from '@auth0/auth0-react';
import { render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import configureStore from 'redux-mock-store';
import { CompanyProvider, useCompany } from './CompanyContext';

// Mock the Auth0 hook
jest.mock('@auth0/auth0-react', () => ({
  useAuth0: jest.fn(),
}));

// Mock the API service
jest.mock('../services/authService', () => ({
  __esModule: true,
  default: {
    getCompanyId: jest.fn().mockResolvedValue('company-123'),
    getUserCompanies: jest.fn().mockResolvedValue([
      { id: 'company-123', name: 'Test Company' },
      { id: 'company-456', name: 'Another Company' },
    ]),
    switchCompany: jest.fn().mockResolvedValue(undefined),
  },
}));

// Create a mock store
const mockStore = configureStore([]);

// Test component that uses the company context
const TestComponent = () => {
  const { currentCompanyId, currentCompanyName, availableCompanies } = useCompany();
  
  return (
    <div>
      <div data-testid="company-id">{currentCompanyId || 'No company ID'}</div>
      <div data-testid="company-name">{currentCompanyName || 'No company name'}</div>
      <div data-testid="companies-count">
        {availableCompanies ? availableCompanies.length : 0} companies available
      </div>
    </div>
  );
};

describe('CompanyContext', () => {
  beforeEach(() => {
    // Mock Auth0 hook implementation
    (useAuth0 as jest.Mock).mockReturnValue({
      isAuthenticated: true,
      user: { sub: 'user-123', email: 'test@example.com' },
      getAccessTokenSilently: jest.fn().mockResolvedValue('mock-token'),
    });
  });

  it('provides company context to child components', async () => {
    // Create a mock store with initial state
    const store = mockStore({
      auth: {
        user: { id: 'user-123', email: 'test@example.com', companyId: 'company-123', companyName: 'Test Company' },
        accessToken: 'mock-token',
        isAuthenticated: true,
        companyId: 'company-123',
        companyContext: {
          currentCompanyId: 'company-123',
          availableCompanies: [
            { id: 'company-123', name: 'Test Company' },
            { id: 'company-456', name: 'Another Company' },
          ],
        },
      },
    });

    render(
      <Provider store={store}>
        <CompanyProvider>
          <TestComponent />
        </CompanyProvider>
      </Provider>
    );

    // Wait for the context to be populated
    await waitFor(() => {
      expect(screen.getByTestId('company-id')).toHaveTextContent('company-123');
      expect(screen.getByTestId('company-name')).toHaveTextContent('Test Company');
      expect(screen.getByTestId('companies-count')).toHaveTextContent('2 companies available');
    });
  });

  it('handles case when no company is available', async () => {
    // Create a mock store with initial state but no company data
    const store = mockStore({
      auth: {
        user: { id: 'user-123', email: 'test@example.com' },
        accessToken: 'mock-token',
        isAuthenticated: true,
        companyId: null,
        companyContext: {
          currentCompanyId: null,
          availableCompanies: null,
        },
      },
    });

    // Override the mock implementation for this test
    (useAuth0 as jest.Mock).mockReturnValue({
      isAuthenticated: true,
      user: { sub: 'user-123', email: 'test@example.com' },
      getAccessTokenSilently: jest.fn().mockResolvedValue('mock-token'),
    });

    render(
      <Provider store={store}>
        <CompanyProvider>
          <TestComponent />
        </CompanyProvider>
      </Provider>
    );

    // Wait for the context to be populated
    await waitFor(() => {
      expect(screen.getByTestId('company-id')).toHaveTextContent('No company ID');
      expect(screen.getByTestId('company-name')).toHaveTextContent('No company name');
      expect(screen.getByTestId('companies-count')).toHaveTextContent('0 companies available');
    });
  });
});