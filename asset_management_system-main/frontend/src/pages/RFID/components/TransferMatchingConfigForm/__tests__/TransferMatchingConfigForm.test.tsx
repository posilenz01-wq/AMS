import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { SnackbarProvider } from 'notistack';
import TransferMatchingConfigForm from '../index';
import rfidService from '../../../../../services/rfidService';

// Mock the rfidService
jest.mock('../../../../../services/rfidService', () => ({
  getTransferMatchingConfigById: jest.fn(),
  createTransferMatchingConfig: jest.fn(),
  updateTransferMatchingConfig: jest.fn(),
}));

// Mock the react-router-dom hooks
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => jest.fn(),
  useParams: () => ({ id: '123' }),
}));

describe('TransferMatchingConfigForm Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const renderComponent = (isEdit = false) => {
    return render(
      <SnackbarProvider>
        <MemoryRouter>
          <TransferMatchingConfigForm isEdit={isEdit} />
        </MemoryRouter>
      </SnackbarProvider>
    );
  };

  test('renders create form correctly', () => {
    renderComponent();
    
    expect(screen.getByText('Create New Configuration')).toBeInTheDocument();
    expect(screen.getByLabelText('Name')).toBeInTheDocument();
    expect(screen.getByLabelText('Description')).toBeInTheDocument();
    expect(screen.getByLabelText('Entry Action')).toBeInTheDocument();
    expect(screen.getByLabelText('Exit Action')).toBeInTheDocument();
    expect(screen.getByLabelText('Active')).toBeInTheDocument();
    expect(screen.getByLabelText('Validate Route')).toBeInTheDocument();
    expect(screen.getByLabelText('Notify on Entry')).toBeInTheDocument();
    expect(screen.getByLabelText('Notify on Exit')).toBeInTheDocument();
    expect(screen.getByLabelText('Notify on Route Violation')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Create' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Cancel' })).toBeInTheDocument();
  });

  test('renders edit form correctly and fetches config data', async () => {
    const mockConfig = {
      data: {
        name: 'Test Config',
        description: 'Test Description',
        entry_action: 'AUTO_CHECKOUT',
        exit_action: 'NOTIFY_ONLY',
        is_active: true,
        validate_route: true,
        notify_on_entry: true,
        notify_on_exit: false,
        notify_on_route_violation: true,
      },
    };
    
    (rfidService.getTransferMatchingConfigById as jest.Mock).mockResolvedValue(mockConfig);
    
    renderComponent(true);
    
    expect(screen.getByText('Edit Configuration')).toBeInTheDocument();
    
    // Wait for the data to be loaded
    await waitFor(() => {
      expect(rfidService.getTransferMatchingConfigById).toHaveBeenCalledWith('123');
    });
    
    // Check if form fields are populated with the mock data
    await waitFor(() => {
      expect(screen.getByLabelText('Name')).toHaveValue('Test Config');
      expect(screen.getByLabelText('Description')).toHaveValue('Test Description');
    });
    
    expect(screen.getByRole('button', { name: 'Update' })).toBeInTheDocument();
  });

  test('submits create form with correct values', async () => {
    (rfidService.createTransferMatchingConfig as jest.Mock).mockResolvedValue({
      data: { id: '456' },
    });
    
    renderComponent();
    
    // Fill out the form
    fireEvent.change(screen.getByLabelText('Name'), {
      target: { value: 'New Config' },
    });
    
    fireEvent.change(screen.getByLabelText('Description'), {
      target: { value: 'New Description' },
    });
    
    // Submit the form
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    
    // Check if the service was called with the correct values
    await waitFor(() => {
      expect(rfidService.createTransferMatchingConfig).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'New Config',
          description: 'New Description',
          is_active: true,
        })
      );
    });
  });

  test('submits edit form with correct values', async () => {
    const mockConfig = {
      data: {
        name: 'Test Config',
        description: 'Test Description',
        entry_action: 'AUTO_CHECKOUT',
        exit_action: 'NOTIFY_ONLY',
        is_active: true,
        validate_route: true,
        notify_on_entry: true,
        notify_on_exit: false,
        notify_on_route_violation: true,
      },
    };
    
    (rfidService.getTransferMatchingConfigById as jest.Mock).mockResolvedValue(mockConfig);
    (rfidService.updateTransferMatchingConfig as jest.Mock).mockResolvedValue({
      data: { id: '123' },
    });
    
    renderComponent(true);
    
    // Wait for the data to be loaded
    await waitFor(() => {
      expect(rfidService.getTransferMatchingConfigById).toHaveBeenCalledWith('123');
    });
    
    // Modify a field
    fireEvent.change(screen.getByLabelText('Name'), {
      target: { value: 'Updated Config' },
    });
    
    // Submit the form
    fireEvent.click(screen.getByRole('button', { name: 'Update' }));
    
    // Check if the service was called with the correct values
    await waitFor(() => {
      expect(rfidService.updateTransferMatchingConfig).toHaveBeenCalledWith(
        '123',
        expect.objectContaining({
          name: 'Updated Config',
          description: 'Test Description',
        })
      );
    });
  });

  test('validates required fields', async () => {
    renderComponent();
    
    // Clear the name field
    fireEvent.change(screen.getByLabelText('Name'), {
      target: { value: '' },
    });
    
    // Submit the form
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    
    // Check if validation error is displayed
    await waitFor(() => {
      expect(screen.getByText('Name is required')).toBeInTheDocument();
    });
    
    // Ensure the service was not called
    expect(rfidService.createTransferMatchingConfig).not.toHaveBeenCalled();
  });
});