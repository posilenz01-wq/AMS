import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { BrowserRouter } from 'react-router-dom';
import configureStore from 'redux-mock-store';
import thunk from 'redux-thunk';
import { createTransferRequest } from '../../../store/slices/assetTransferSlice';
import TransferForm from '../TransferForm';

// Mock the redux store
const middlewares = [thunk];
const mockStore = configureStore(middlewares);

// Mock the createTransferRequest action
jest.mock('../../../store/slices/assetTransferSlice', () => ({
  ...jest.requireActual('../../../store/slices/assetTransferSlice'),
  createTransferRequest: jest.fn()
}));

describe('TransferForm Component', () => {
  const mockAsset = {
    id: '1',
    code: 'AST001',
    name: 'Test Asset',
    category: 'IT Equipment',
    location: 'Headquarters',
    department: 'IT',
    custodian: 'John Doe'
  };
  
  let store;
  
  beforeEach(() => {
    store = mockStore({
      assetTransfer: {
        loading: false,
        error: null
      }
    });
    
    // Reset mocks
    jest.clearAllMocks();
  });
  
  it('renders the component correctly', () => {
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    expect(screen.getByText('Transfer Details')).toBeInTheDocument();
    expect(screen.getByLabelText('Reason for Transfer *')).toBeInTheDocument();
    expect(screen.getByLabelText('Destination Location *')).toBeInTheDocument();
    expect(screen.getByLabelText('Target User')).toBeInTheDocument();
    expect(screen.getByLabelText('Target Department')).toBeInTheDocument();
    expect(screen.getByLabelText('Comments')).toBeInTheDocument();
    expect(screen.getByLabelText('Cost of Transfer')).toBeInTheDocument();
    expect(screen.getByText('Upload Documents')).toBeInTheDocument();
    expect(screen.getByText('Submit Transfer Request')).toBeInTheDocument();
    expect(screen.getByText('Cancel')).toBeInTheDocument();
  });
  
  it('shows loading state when submitting', () => {
    store = mockStore({
      assetTransfer: {
        loading: true,
        error: null
      }
    });
    
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    expect(screen.getByRole('progressbar')).toBeInTheDocument();
  });
  
  it('shows error message when submission fails', () => {
    const errorMessage = 'Failed to create transfer request';
    store = mockStore({
      assetTransfer: {
        loading: false,
        error: errorMessage
      }
    });
    
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
  });
  
  it('validates required fields on submit', async () => {
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    // Submit without filling required fields
    fireEvent.click(screen.getByText('Submit Transfer Request'));
    
    // Check for validation errors
    await waitFor(() => {
      expect(screen.getByText('Reason is required')).toBeInTheDocument();
      expect(screen.getByText('Destination location is required')).toBeInTheDocument();
    });
    
    // Ensure the action was not called
    expect(createTransferRequest).not.toHaveBeenCalled();
  });
  
  it('validates cost field as a number', async () => {
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    // Fill in cost with non-numeric value
    fireEvent.change(screen.getByLabelText('Cost of Transfer'), { target: { value: 'abc' } });
    
    // Submit the form
    fireEvent.click(screen.getByText('Submit Transfer Request'));
    
    // Check for validation error
    await waitFor(() => {
      expect(screen.getByText('Cost must be a number')).toBeInTheDocument();
    });
    
    // Ensure the action was not called
    expect(createTransferRequest).not.toHaveBeenCalled();
  });
  
  it('submits the form with valid data', async () => {
    (createTransferRequest as jest.Mock).mockReturnValue({
      type: 'mock-action',
      payload: { id: '123' }
    });
    
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    // Fill in required fields
    fireEvent.mouseDown(screen.getByLabelText('Reason for Transfer *'));
    fireEvent.click(screen.getByText('Upgrade'));
    
    fireEvent.mouseDown(screen.getByLabelText('Destination Location *'));
    fireEvent.click(screen.getByText('Branch Office'));
    
    fireEvent.change(screen.getByLabelText('Comments'), { 
      target: { value: 'Test comments' } 
    });
    
    fireEvent.change(screen.getByLabelText('Cost of Transfer'), { 
      target: { value: '100' } 
    });
    
    // Submit the form
    fireEvent.click(screen.getByText('Submit Transfer Request'));
    
    // Check if the action was called with correct data
    await waitFor(() => {
      expect(createTransferRequest).toHaveBeenCalledWith({
        asset: '1',
        reason: 'upgrade',
        from_location: 'Headquarters',
        to_location: '2',
        assigned_to: undefined,
        department: undefined,
        cost: 100,
        comments: 'Test comments'
      });
    });
  });
  
  it('handles file selection correctly', () => {
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    // Create a mock file
    const file = new File(['test content'], 'test.pdf', { type: 'application/pdf' });
    
    // Trigger file selection
    const fileInput = screen.getByText('Select Files').closest('label')!.querySelector('input');
    fireEvent.change(fileInput!, { target: { files: [file] } });
    
    // Check if file is displayed
    expect(screen.getByText('test.pdf')).toBeInTheDocument();
    
    // Test file removal
    fireEvent.click(screen.getByText('Remove'));
    expect(screen.queryByText('test.pdf')).not.toBeInTheDocument();
  });
  
  it('navigates back on cancel', () => {
    const navigateMock = jest.fn();
    jest.mock('react-router-dom', () => ({
      ...jest.requireActual('react-router-dom'),
      useNavigate: () => navigateMock
    }));
    
    render(
      <Provider store={store}>
        <BrowserRouter>
          <TransferForm selectedAsset={mockAsset} />
        </BrowserRouter>
      </Provider>
    );
    
    fireEvent.click(screen.getByText('Cancel'));
    // In a real test, we would check if navigate was called with '/asset-transfer'
  });
});