import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { BrowserRouter } from 'react-router-dom';
import { configureStore } from '@reduxjs/toolkit';
import MovementHistory from '../MovementHistory';
import { movementHistoryApi } from '@/store/api/movementHistoryApi';

// Mock the API
jest.mock('@/store/api/movementHistoryApi', () => ({
  useGetAssetMovementHistoryQuery: jest.fn(),
  useLazyExportMovementHistoryQuery: jest.fn(),
  movementHistoryApi: {
    reducerPath: 'movementHistoryApi',
    reducer: jest.fn(),
    middleware: jest.fn(() => next => action => next(action)),
    endpoints: {}
  }
}));

// Mock data
const mockMovements = {
  count: 2,
  next: null,
  previous: null,
  results: [
    {
      id: '1',
      asset: '123',
      reader: '456',
      reader_detail: { name: 'Main Entrance Reader' },
      location: '789',
      location_detail: { name: 'Main Building' },
      timestamp: '2025-10-25T10:00:00Z',
      movement_type: 'ENTRY',
      is_authorized: true,
      transfer_request: '111',
      transfer_request_detail: { transfer_number: 'TR-001' }
    },
    {
      id: '2',
      asset: '123',
      reader: '456',
      reader_detail: { name: 'Exit Reader' },
      location: '789',
      location_detail: { name: 'Main Building' },
      timestamp: '2025-10-26T15:30:00Z',
      movement_type: 'EXIT',
      is_authorized: false,
      transfer_request: null,
      transfer_request_detail: null
    }
  ]
};

// Create a mock store
const createMockStore = () => {
  return configureStore({
    reducer: {
      [movementHistoryApi.reducerPath]: movementHistoryApi.reducer
    },
    middleware: getDefaultMiddleware => 
      getDefaultMiddleware().concat(movementHistoryApi.middleware)
  });
};

// Mock navigate function
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate
}));

describe('MovementHistory Component', () => {
  beforeEach(() => {
    // Reset mocks
    jest.clearAllMocks();
  });

  test('renders loading state correctly', () => {
    // Mock loading state
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Check if loading indicator is displayed
    expect(screen.getByRole('progressbar')).toBeInTheDocument();
  });

  test('renders error state correctly', () => {
    // Mock error state
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: null,
      isLoading: false,
      error: 'Failed to fetch data',
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Check if error message is displayed
    expect(screen.getByText(/An error occurred while fetching movement history/i)).toBeInTheDocument();
  });

  test('renders empty state correctly', () => {
    // Mock empty data
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: { count: 0, next: null, previous: null, results: [] },
      isLoading: false,
      error: null,
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Check if empty state message is displayed
    expect(screen.getByText(/No movement history found for this asset/i)).toBeInTheDocument();
  });

  test('renders movement history data correctly', () => {
    // Mock successful data fetch
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: mockMovements,
      isLoading: false,
      error: null,
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Check if table headers are displayed
    expect(screen.getByText('Location')).toBeInTheDocument();
    expect(screen.getByText('Reader')).toBeInTheDocument();
    expect(screen.getByText('Movement')).toBeInTheDocument();
    expect(screen.getByText('Timestamp')).toBeInTheDocument();
    expect(screen.getByText('Authorization')).toBeInTheDocument();
    expect(screen.getByText('Transfer')).toBeInTheDocument();

    // Check if movement data is displayed
    expect(screen.getByText('Main Building')).toBeInTheDocument();
    expect(screen.getByText('Main Entrance Reader')).toBeInTheDocument();
    expect(screen.getByText('Exit Reader')).toBeInTheDocument();
    expect(screen.getByText('TR-001')).toBeInTheDocument();
    expect(screen.getByText('N/A')).toBeInTheDocument();
  });

  test('handles export functionality correctly', async () => {
    // Mock URL and DOM APIs
    const mockCreateObjectURL = jest.fn().mockReturnValue('mock-url');
    const mockRevokeObjectURL = jest.fn();
    const originalCreateElement = document.createElement;
    const mockAppendChild = jest.fn();
    const mockRemoveChild = jest.fn();
    const mockClick = jest.fn();

    // Save original methods
    const originalCreateObjectURL = window.URL.createObjectURL;
    const originalRevokeObjectURL = window.URL.revokeObjectURL;
    const originalAppendChild = document.body.appendChild;
    const originalRemoveChild = document.body.removeChild;

    // Mock methods
    window.URL.createObjectURL = mockCreateObjectURL;
    window.URL.revokeObjectURL = mockRevokeObjectURL;
    document.body.appendChild = mockAppendChild;
    document.body.removeChild = mockRemoveChild;
    document.createElement = jest.fn().mockImplementation((tag) => {
      const element = originalCreateElement.call(document, tag);
      if (tag === 'a') {
        element.click = mockClick;
      }
      return element;
    });

    // Mock successful data fetch
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: mockMovements,
      isLoading: false,
      error: null,
      refetch: jest.fn()
    });
    
    // Mock export function
    const mockExportFn = jest.fn().mockResolvedValue({
      data: new Blob(['mock data'], { type: 'application/vnd.ms-excel' })
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      mockExportFn,
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Click export button
    fireEvent.click(screen.getByText('Export'));

    // Wait for export to complete
    await waitFor(() => {
      expect(mockExportFn).toHaveBeenCalled();
      expect(mockCreateObjectURL).toHaveBeenCalled();
      expect(mockClick).toHaveBeenCalled();
      expect(mockRevokeObjectURL).toHaveBeenCalled();
    });

    // Restore original methods
    window.URL.createObjectURL = originalCreateObjectURL;
    window.URL.revokeObjectURL = originalRevokeObjectURL;
    document.body.appendChild = originalAppendChild;
    document.body.removeChild = originalRemoveChild;
    document.createElement = originalCreateElement;
  });

  test('navigates to transfer details when clicking on transfer chip', () => {
    // Mock successful data fetch
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: mockMovements,
      isLoading: false,
      error: null,
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Click on transfer chip
    fireEvent.click(screen.getByText('TR-001'));

    // Check if navigate was called with the correct path
    expect(mockNavigate).toHaveBeenCalledWith('/asset-transfer/111');
  });

  test('navigates to all movements page when clicking view all button', () => {
    // Mock successful data fetch
    (movementHistoryApi.useGetAssetMovementHistoryQuery as jest.Mock).mockReturnValue({
      data: mockMovements,
      isLoading: false,
      error: null,
      refetch: jest.fn()
    });
    
    (movementHistoryApi.useLazyExportMovementHistoryQuery as jest.Mock).mockReturnValue([
      jest.fn(),
      { isLoading: false }
    ]);

    render(
      <Provider store={createMockStore()}>
        <BrowserRouter>
          <MovementHistory assetId="123" />
        </BrowserRouter>
      </Provider>
    );

    // Click on view all button
    fireEvent.click(screen.getByText('View All Movements'));

    // Check if navigate was called with the correct path
    expect(mockNavigate).toHaveBeenCalledWith('/rfid/movements');
  });
});