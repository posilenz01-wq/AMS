import { fireEvent, render, screen } from '@testing-library/react';
import { useCompany } from '../../../contexts/CompanyContext';
import CompanySwitcher from './CompanySwitcher';

// Mock the useCompany hook
jest.mock('../../../contexts/CompanyContext', () => ({
  useCompany: jest.fn(),
}));

describe('CompanySwitcher', () => {
  const mockSwitchCompany = jest.fn();
  
  beforeEach(() => {
    jest.clearAllMocks();
    // Default mock implementation
    (useCompany as jest.Mock).mockReturnValue({
      currentCompanyId: 'company-123',
      currentCompanyName: 'Test Company',
      availableCompanies: [
        { id: 'company-123', name: 'Test Company' },
        { id: 'company-456', name: 'Another Company' },
      ],
      isLoading: false,
      error: null,
      switchCompany: mockSwitchCompany,
    });
  });

  it('renders company name when a company is selected', () => {
    render(<CompanySwitcher />);
    expect(screen.getByText('Test Company')).toBeInTheDocument();
  });

  it('renders dropdown with available companies', () => {
    render(<CompanySwitcher />);
    
    // Open the dropdown
    fireEvent.click(screen.getByText('Test Company'));
    
    // Check that both companies are in the dropdown
    expect(screen.getByText('Test Company')).toBeInTheDocument();
    expect(screen.getByText('Another Company')).toBeInTheDocument();
  });

  it('calls switchCompany when a different company is selected', () => {
    render(<CompanySwitcher />);
    
    // Open the dropdown
    fireEvent.click(screen.getByText('Test Company'));
    
    // Select the other company
    fireEvent.click(screen.getByText('Another Company'));
    
    // Check that switchCompany was called with the correct ID
    expect(mockSwitchCompany).toHaveBeenCalledWith('company-456');
  });

  it('does not call switchCompany when the same company is selected', () => {
    render(<CompanySwitcher />);
    
    // Open the dropdown
    fireEvent.click(screen.getByText('Test Company'));
    
    // Select the same company
    fireEvent.click(screen.getByText('Test Company'));
    
    // Check that switchCompany was not called
    expect(mockSwitchCompany).not.toHaveBeenCalled();
  });

  it('shows loading state when switching companies', () => {
    // Mock the loading state
    (useCompany as jest.Mock).mockReturnValue({
      currentCompanyId: 'company-123',
      currentCompanyName: 'Test Company',
      availableCompanies: [
        { id: 'company-123', name: 'Test Company' },
        { id: 'company-456', name: 'Another Company' },
      ],
      isLoading: true,
      error: null,
      switchCompany: mockSwitchCompany,
    });
    
    render(<CompanySwitcher />);
    
    // Check that the button is disabled when loading
    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });

  it('does not render dropdown when only one company is available', () => {
    // Mock with only one company
    (useCompany as jest.Mock).mockReturnValue({
      currentCompanyId: 'company-123',
      currentCompanyName: 'Test Company',
      availableCompanies: [
        { id: 'company-123', name: 'Test Company' },
      ],
      isLoading: false,
      error: null,
      switchCompany: mockSwitchCompany,
    });
    
    render(<CompanySwitcher />);
    
    // Should show company name but not as a button
    expect(screen.getByText('Test Company')).toBeInTheDocument();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});