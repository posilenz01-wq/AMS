import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import AssetDetails from '../AssetDetails';

const mockUseGetAssetByIdQuery = vi.fn();

vi.mock('@/store/api/assetApi', () => ({
  useGetAssetByIdQuery: (...args: unknown[]) => mockUseGetAssetByIdQuery(...args),
}));
vi.mock('@/services/assetService', () => ({
  default: {
    getAssetTransferHistoryById: vi.fn().mockResolvedValue({ results: [] }),
    getAssetAuditRequestsById: vi.fn().mockResolvedValue({ results: [] }),
    getAssetScheduledActivitiesById: vi.fn().mockResolvedValue({ results: [] }),
  },
}));
vi.mock('@/services/documentService', () => ({ viewDocumentInline: vi.fn() }));
// Avoid loading the whole icons barrel (EMFILE on Windows)
vi.mock('@mui/icons-material', () => ({ InsertDriveFile: () => null }));
vi.mock('@/components/common/CurrencyFormat', () => ({ useCurrency: () => ({ currencySymbol: '$' }) }));
vi.mock('@/utils/autoPaginationNavigation', () => ({
  useCompletePaginationNavigation: () => ({ backToListing: vi.fn(), toEdit: vi.fn() }),
}));
vi.mock('@/components/barcodes', () => ({ Barcode: () => null }));
vi.mock('@/components/common/PrintStickerDialog', () => ({ default: () => null }));
vi.mock('@/components/common/CustomFieldsDisplay', () => ({ default: () => null }));
vi.mock('@/components/common/ImageGallery', () => ({ ImageGallery: () => null }));
vi.mock('../DepreciationSummaryCards', () => ({ default: () => null }));
vi.mock('../TransferHistory', () => ({ default: () => null }));
vi.mock('../AuditTasks', () => ({ default: () => null }));
vi.mock('../ScheduleActivity', () => ({ default: () => null }));

// Shape returned by AssetSerializer.get_warranties_detail (single object, not a list)
const warranty = {
  id: 'w1',
  warranty_from: '2026-01-15',
  warranty_to: '2027-01-14',
  warranty_vendor_detail: { id: 'v1', name: 'Acme Warranty Co' },
  amc_vendor_detail: { id: 'v2', name: 'Beta AMC Services' },
  insurance_start_date: '2026-02-01',
  insurance_end_date: '2027-01-31',
  amc_start_date: '2026-03-01',
  amc_end_date: '2027-02-28',
  documents_detail: [],
};

const baseAsset = { id: 'a1', asset_name: 'Test Laptop', asset_code: 'AST-001' };

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={['/assets/a1']}>
      <Routes>
        <Route path="/assets/:id" element={<AssetDetails />} />
      </Routes>
    </MemoryRouter>,
  );

const openWarrantyTab = () => fireEvent.click(screen.getByRole('tab', { name: 'Warranty Details' }));

describe('AssetDetails - Warranty Details tab', () => {
  beforeEach(() => mockUseGetAssetByIdQuery.mockReset());

  it('shows the warranty returned in warranties_detail', () => {
    mockUseGetAssetByIdQuery.mockReturnValue({
      data: { ...baseAsset, warranties_detail: warranty },
      isLoading: false,
      error: undefined,
    });
    renderPage();
    openWarrantyTab();

    expect(screen.queryByText('No warranty details available')).not.toBeInTheDocument();
    expect(screen.getByText('15 January 2026')).toBeInTheDocument();
    expect(screen.getByText('14 January 2027')).toBeInTheDocument();
    expect(screen.getByText('Acme Warranty Co')).toBeInTheDocument();
    expect(screen.getByText('Beta AMC Services')).toBeInTheDocument();
    expect(screen.getByText('01 February 2026')).toBeInTheDocument();
    expect(screen.getByText('31 January 2027')).toBeInTheDocument();
    expect(screen.getByText('01 March 2026')).toBeInTheDocument();
    expect(screen.getByText('28 February 2027')).toBeInTheDocument();
  });

  it('shows the empty state when the asset has no warranty', () => {
    mockUseGetAssetByIdQuery.mockReturnValue({
      data: { ...baseAsset, warranties_detail: null },
      isLoading: false,
      error: undefined,
    });
    renderPage();
    openWarrantyTab();

    expect(screen.getByText('No warranty details available')).toBeInTheDocument();
  });
});
