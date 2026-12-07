import { render, screen } from '@testing-library/react';
import { useAuth0 } from '@auth0/auth0-react';
import InvitationHandler from '../InvitationHandler';

// Mock the useAuth0 hook
jest.mock('@auth0/auth0-react', () => ({
  useAuth0: jest.fn(),
}));

// Mock window.location
const mockLocation = {
  origin: 'http://localhost:3000',
  search: '',
};

Object.defineProperty(window, 'location', {
  value: mockLocation,
  writable: true,
});

// Helper function to set URL search params
const setUrlParams = (params: Record<string, string>) => {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    searchParams.set(key, value);
  });
  mockLocation.search = `?${searchParams.toString()}`;
};

describe('InvitationHandler', () => {
  const mockLoginWithRedirect = jest.fn();
  
  beforeEach(() => {
    jest.clearAllMocks();
    (useAuth0 as jest.Mock).mockReturnValue({
      loginWithRedirect: mockLoginWithRedirect,
    });
  });

  test('should not call loginWithRedirect when no invitation params are present', () => {
    setUrlParams({});
    render(<InvitationHandler />);
    expect(mockLoginWithRedirect).not.toHaveBeenCalled();
  });

  test('should call loginWithRedirect when invitation and organization params are present', () => {
    setUrlParams({
      invitation: 'test-invitation',
      organization: 'test-org'
    });
    render(<InvitationHandler />);
    
    expect(mockLoginWithRedirect).toHaveBeenCalledWith({
      appState: {
        invitation: 'test-invitation',
        returnTo: 'http://localhost:3000',
        organizationName: undefined
      },
      authorizationParams: {
        organization: 'test-org',
        invitation: 'test-invitation',
        screen_hint: 'signup'
      }
    });
  });

  test('should include organization_name in appState when provided', () => {
    setUrlParams({
      invitation: 'test-invitation',
      organization: 'test-org',
      organization_name: 'Test Organization'
    });
    render(<InvitationHandler />);
    
    expect(mockLoginWithRedirect).toHaveBeenCalledWith({
      appState: {
        invitation: 'test-invitation',
        returnTo: 'http://localhost:3000',
        organizationName: 'Test Organization'
      },
      authorizationParams: {
        organization: 'test-org',
        invitation: 'test-invitation',
        screen_hint: 'signup'
      }
    });
  });

  test('should show loading indicator when redirecting', () => {
    setUrlParams({
      invitation: 'test-invitation',
      organization: 'test-org'
    });
    render(<InvitationHandler />);
    
    const loadingText = screen.getByText(/redirecting to complete your signup/i);
    expect(loadingText).toBeInTheDocument();
  });
});