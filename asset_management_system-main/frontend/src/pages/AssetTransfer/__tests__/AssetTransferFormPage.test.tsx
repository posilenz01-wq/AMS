import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import configureStore from 'redux-mock-store';
import thunk from 'redux-thunk';
import { createTransferRequest, searchAssets } from '../../../store/slices/assetTransferSlice';
import AssetTransferFormPage from '../AssetTransferFormPage';

// Mock the redux store
const middlewares = [thunk];
const mockStore = configureStore(middlewares);

// Mock the redux actions
jest.mock('../../../store/slices/assetTransferSlice', () => ({
  ...jest.requireActual('../../../store/slices/assetTransferSlice'),
  searchAssets: jest.fn(),
  createTransferRequest: jest.fn()
}));

// Mock the useNavigate hook
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate
}));

describe('AssetTransferFormPage Integration', () => {
  let store;
  
  beforeEach(() => {
    store = mockStore({
      assetTransfer: {
        searchResults: [],
        selectedAssets: [],
        loading: false,
        error: null
      }
    });
    
    // Reset mocks
    jest.clearAllMocks();
    mockNavigate.mockClear();
  });
  
  it('renders the page with AssetSearch and without TransferForm initially', () => {
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Check if the page title is rendered
    expect(screen.getByText('New Asset Transfer')).toBeInTheDocument();
    
    // Check if AssetSearch component is rendered
    expect(screen.getByText('Search Asset')).toBeInTheDocument();
    
    // Check if the message to select an asset is displayed
    expect(screen.getByText('Please select an asset to continue with the transfer request.')).toBeInTheDocument();
    
    // Check that TransferForm is not rendered yet
    expect(screen.queryByText('Transfer Details')).not.toBeInTheDocument();
  });
  
  it('displays TransferForm when an asset is selected', async () => {
    // Mock search results
    const mockSearchResults = [
      { id: '1', code: 'AST001', name: 'Test Asset', category: 'IT', location: 'HQ' }
    ];
    
    store = mockStore({
      assetTransfer: {
        searchResults: mockSearchResults,
        selectedAssets: [],
        loading: false,
        error: null
      }
    });
    
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Search for an asset
    const searchInput = screen.getByLabelText('Search by asset code or name');
    fireEvent.change(searchInput, { target: { value: 'test' } });
    
    // Mock the search action
    (searchAssets as jest.Mock).mockReturnValue({
      type: 'assetTransfer/searchAssets/fulfilled',
      payload: mockSearchResults
    });
    
    // Wait for debounce
    await waitFor(() => {
      expect(searchAssets).toHaveBeenCalledWith('test');
    }, { timeout: 600 });
    
    // Update the store with search results
    store = mockStore({
      assetTransfer: {
        searchResults: mockSearchResults,
        selectedAssets: [],
        loading: false,
        error: null
      }
    });
    
    // Re-render with updated store
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Open the dropdown
    fireEvent.focus(searchInput);
    fireEvent.keyDown(searchInput, { key: 'ArrowDown' });
    
    // Select the asset
    fireEvent.click(screen.getByText('AST001 - Test Asset'));
    
    // Check if TransferForm is now displayed
    expect(screen.getByText('Transfer Details')).toBeInTheDocument();
    expect(screen.getByLabelText('Reason for Transfer *')).toBeInTheDocument();
    expect(screen.getByLabelText('Destination Location *')).toBeInTheDocument();
  });
  
  it('navigates back when Back button is clicked', () => {
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Click the Back button
    fireEvent.click(screen.getByText('Back'));
    
    // Check if navigate was called with the correct path
    expect(mockNavigate).toHaveBeenCalledWith('/asset-transfer');
  });
  
  it('submits the transfer request and navigates to detail page on success', async () => {
    // Mock selected asset
    const mockAsset = { 
      id: '1', 
      code: 'AST001', 
      name: 'Test Asset', 
      category: 'IT Equipment', 
      location: 'Headquarters',
      department: 'IT',
      custodian: 'John Doe'
    };
    
    store = mockStore({
      assetTransfer: {
        searchResults: [mockAsset],
        selectedAssets: [],
        loading: false,
        error: null
      }
    });
    
    // Mock successful transfer request
    (createTransferRequest as jest.Mock).mockReturnValue({
      type: 'assetTransfer/createTransferRequest/fulfilled',
      payload: { id: '123' }
    });
    
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Select the asset
    const searchInput = screen.getByLabelText('Search by asset code or name');
    fireEvent.focus(searchInput);
    fireEvent.change(searchInput, { target: { value: 'test' } });
    
    // Update the component state to show the asset is selected
    // In a real test, we would need to mock the component's internal state
    // For this example, we'll re-render with a different store state
    
    store = mockStore({
      assetTransfer: {
        searchResults: [mockAsset],
        selectedAssets: [],
        loading: false,
        error: null,
        currentAsset: mockAsset
      }
    });
    
    // Re-render with updated store
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Now the TransferForm should be visible
    // Fill in required fields
    const reasonSelect = screen.getByLabelText('Reason for Transfer *');
    fireEvent.mouseDown(reasonSelect);
    fireEvent.click(screen.getByText('Upgrade'));
    
    const locationSelect = screen.getByLabelText('Destination Location *');
    fireEvent.mouseDown(locationSelect);
    fireEvent.click(screen.getByText('Branch Office'));
    
    // Submit the form
    fireEvent.click(screen.getByText('Submit Transfer Request'));
    
    // Check if the action was called with correct data
    await waitFor(() => {
      expect(createTransferRequest).toHaveBeenCalled();
    });
    
    // Check if navigation occurred to the detail page
    expect(mockNavigate).toHaveBeenCalledWith('/asset-transfer/123');
  });
  
  it('shows error message when there is an API error', () => {
    const errorMessage = 'Failed to create transfer request';
    
    store = mockStore({
      assetTransfer: {
        searchResults: [],
        selectedAssets: [],
        loading: false,
        error: errorMessage
      }
    });
    
    render(
      <Provider store={store}>
        <MemoryRouter>
          <AssetTransferFormPage />
        </MemoryRouter>
      </Provider>
    );
    
    // Check if error message is displayed
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
  });
});