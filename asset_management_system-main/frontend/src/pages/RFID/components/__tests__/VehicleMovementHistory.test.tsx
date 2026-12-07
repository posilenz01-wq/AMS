import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import VehicleMovementHistory from '../VehicleMovementHistory';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

const mockUseGetVehicleMovementHistoryQuery = vi.fn();

vi.mock('@/store/api/movementHistoryApi', () => ({
  useGetVehicleMovementHistoryQuery: (...args: unknown[]) => mockUseGetVehicleMovementHistoryQuery(...args),
}));
// Avoid loading the whole icons barrel (EMFILE on Windows)
vi.mock('@mui/icons-material', () => ({ FilterList: () => null, Info: () => null }));

// MovementSession rows, as returned by GET rfid/vehicles/<id>/movement-sessions/
const sessions = [
  {
    id: '1',
    vehicle: '123',
    asset: 'a1',
    asset_detail: { id: 'a1', asset_tag: 'LAP-0001', asset_name: 'Lenovo ThinkPad T14', name: 'LAP-0001' },
    movement_status: 'checkout',
    movement_status_display: 'Check-out',
    reader: '456',
    reader_detail: {
      id: '456',
      name: 'Main Gate Reader',
      reader_type: 'exit',
      reader_type_display: 'Exit',
      location_detail: { id: '789', name: 'Main Building' },
    },
    is_authorized: true,
    scanned_at: '2026-10-25T10:00:00Z',
    created_at: '2026-10-25T10:00:05Z',
  },
  {
    id: '2',
    vehicle: '123',
    asset: null,
    asset_detail: null,
    movement_status: 'checkin',
    movement_status_display: 'Check-in',
    reader: '457',
    reader_detail: {
      id: '457',
      name: 'Yard Reader',
      reader_type: 'entry',
      reader_type_display: 'Entry',
      location_detail: null,
    },
    is_authorized: false,
    scanned_at: '2026-10-26T15:30:00Z',
    created_at: '2026-10-26T15:30:02Z',
  },
  {
    id: '3',
    vehicle: '123',
    asset: null,
    asset_detail: null,
    movement_status: 'force_checkin',
    movement_status_display: 'Force Check-in',
    reader: null,
    reader_detail: null,
    is_authorized: true,
    scanned_at: '2026-10-27T09:00:00Z',
    force_closure_comments: 'Gate reader offline',
    created_at: '2026-10-27T09:00:00Z',
  },
];

const mockQuery = (result: Record<string, unknown>) =>
  mockUseGetVehicleMovementHistoryQuery.mockReturnValue({
    data: undefined,
    isLoading: false,
    error: undefined,
    ...result,
  });

const lastQueryArgs = () => mockUseGetVehicleMovementHistoryQuery.mock.calls.at(-1)?.[0];

describe('VehicleMovementHistory', () => {
  beforeEach(() => {
    mockUseGetVehicleMovementHistoryQuery.mockReset();
  });

  it('shows a spinner while loading', () => {
    mockQuery({ isLoading: true });

    render(<VehicleMovementHistory vehicleId="123" />);

    expect(screen.getByRole('progressbar')).toBeInTheDocument();
  });

  it('shows an error when the history cannot be loaded', () => {
    mockQuery({ error: { status: 500 } });

    render(<VehicleMovementHistory vehicleId="123" />);

    expect(screen.getByText(/Failed to load movement history/i)).toBeInTheDocument();
  });

  it('requests the first page of the vehicle movement sessions', () => {
    mockQuery({ data: { count: 0, next: null, previous: null, results: [] } });

    render(<VehicleMovementHistory vehicleId="123" />);

    expect(lastQueryArgs()).toEqual({
      vehicleId: '123',
      is_authorized: undefined,
      start_date: undefined,
      end_date: undefined,
      page: 1,
      limit: DEFAULT_PAGE_SIZE,
    });
    expect(screen.getByText('No movement history found for this vehicle.')).toBeInTheDocument();
  });

  it('renders each movement session', () => {
    mockQuery({ data: { count: 3, next: null, previous: null, results: sessions } });

    render(<VehicleMovementHistory vehicleId="123" />);

    ['Date & Time', 'Event', 'Reader / Location', 'Asset', 'Status'].forEach((header) =>
      expect(screen.getByRole('columnheader', { name: header })).toBeInTheDocument()
    );
    expect(screen.getByText('Check-out')).toBeInTheDocument();
    expect(screen.getByText('Main Gate Reader (Main Building)')).toBeInTheDocument();
    expect(screen.getByText('LAP-0001 - Lenovo ThinkPad T14')).toBeInTheDocument();
    expect(screen.getByText('Check-in')).toBeInTheDocument();
    expect(screen.getByText('Yard Reader')).toBeInTheDocument();
    expect(screen.getByText('Force Check-in')).toBeInTheDocument();
    expect(screen.getByText('Force-closed (no RFID scan)')).toBeInTheDocument();
    expect(screen.getAllByText('Authorized')).toHaveLength(2);
    expect(screen.getByText('Unauthorized')).toBeInTheDocument();
    // The export endpoint was removed with the old movement models
    expect(screen.queryByRole('button', { name: /export/i })).not.toBeInTheDocument();
  });

  it('sends the status filter to the API and goes back to the first page', () => {
    mockQuery({ data: { count: 120, next: null, previous: null, results: sessions } });

    render(<VehicleMovementHistory vehicleId="123" />);

    fireEvent.click(screen.getByRole('button', { name: /next page/i }));
    expect(lastQueryArgs()).toMatchObject({ page: 2, is_authorized: undefined });

    fireEvent.mouseDown(screen.getByRole('combobox', { name: /Movement Status/i }));
    fireEvent.click(screen.getByRole('option', { name: 'Unauthorized Only' }));

    expect(lastQueryArgs()).toMatchObject({ vehicleId: '123', is_authorized: false, page: 1 });
  });
});
