import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import OrganizationList from '../OrganizationList';
import { useListOrganizationsQuery } from '../../../store/api/organizationApi';

vi.mock('../../../store/api/organizationApi', () => ({
  useListOrganizationsQuery: vi.fn(),
}));

const mockedQuery = useListOrganizationsQuery as unknown as ReturnType<typeof vi.fn>;

const buildOrganizations = (count: number) =>
  Array.from({ length: count }, (_, index) => ({
    id: `org-${index + 1}`,
    name: `Organization ${index + 1}`,
    slug: `organization-${index + 1}`,
    description: 'A test organization',
    sso_enabled: false,
    sso_provider: null,
    is_active: true,
    provisioning_status: 'completed',
    organization_id: `auth0-org-${index + 1}`,
    user_count: 3,
    created_at: '2026-01-01T00:00:00Z',
  }));

// Shows the current URL so tests can assert on the persisted pagination state.
const LocationProbe = () => {
  const location = useLocation();
  return <div data-testid="location">{`${location.pathname}${location.search}`}</div>;
};

// Stands in for OrganizationEdit: it returns to wherever the list said it came
// from, which is exactly what handleCancel/onSubmit do on the real screen.
const StubOrganizationEdit = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? '/admin/organization';
  return (
    <button type="button" onClick={() => navigate(from)}>
      Cancel
    </button>
  );
};

const renderList = (initialEntry = '/admin/organization') =>
  render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <LocationProbe />
      <Routes>
        <Route path="/admin/organization" element={<OrganizationList />} />
        <Route path="/admin/organization/:id/edit" element={<StubOrganizationEdit />} />
      </Routes>
    </MemoryRouter>
  );

const lastQueryParams = () =>
  mockedQuery.mock.calls[mockedQuery.mock.calls.length - 1][0];

describe('OrganizationList pagination state', () => {
  beforeEach(() => {
    mockedQuery.mockReset();
    mockedQuery.mockReturnValue({
      data: { results: buildOrganizations(10), count: 42 },
      error: undefined,
      isLoading: false,
      isFetching: false,
      refetch: vi.fn(),
    });
  });

  it('defaults to the first page when the URL carries no pagination params', () => {
    renderList();

    expect(lastQueryParams()).toEqual({ page: 1, per_page: 10 });
  });

  it('restores the page and page size from the URL on mount', () => {
    renderList('/admin/organization?page=3&per_page=25');

    expect(lastQueryParams()).toEqual({ page: 3, per_page: 25 });
  });

  it('falls back to defaults for out-of-range or malformed params', () => {
    renderList('/admin/organization?page=abc&per_page=999');

    expect(lastQueryParams()).toEqual({ page: 1, per_page: 10 });
  });

  it('writes the selected page into the URL', () => {
    renderList();

    fireEvent.click(screen.getByRole('button', { name: /go to next page/i }));

    expect(screen.getByTestId('location')).toHaveTextContent(
      '/admin/organization?page=2&per_page=10'
    );
    expect(lastQueryParams()).toEqual({ page: 2, per_page: 10 });
  });

  it('resets to the first page when the page size changes', () => {
    renderList('/admin/organization?page=3&per_page=10');

    fireEvent.mouseDown(screen.getByRole('combobox', { name: /rows per page/i }));
    fireEvent.click(screen.getByRole('option', { name: '25' }));

    expect(lastQueryParams()).toEqual({ page: 1, per_page: 25 });
  });

  it('keeps the selected page when going to Edit and back to the list', () => {
    renderList();

    const nextPage = screen.getByRole('button', { name: /go to next page/i });
    fireEvent.click(nextPage);
    fireEvent.click(nextPage);
    expect(lastQueryParams()).toEqual({ page: 3, per_page: 10 });

    fireEvent.click(screen.getAllByAltText('Edit')[0]);
    const cancel = screen.getByRole('button', { name: 'Cancel' });

    fireEvent.click(cancel);

    expect(screen.getByTestId('location')).toHaveTextContent(
      '/admin/organization?page=3&per_page=10'
    );
    expect(lastQueryParams()).toEqual({ page: 3, per_page: 10 });
  });

  it('resets to the first page when a column filter is applied', async () => {
    renderList('/admin/organization?page=3&per_page=10');

    const nameHeader = screen.getByRole('columnheader', { name: 'Name' });
    fireEvent.click(within(nameHeader).getByRole('button'));
    fireEvent.change(screen.getByPlaceholderText('Search name...'), {
      target: { value: 'acme' },
    });

    expect(screen.getByTestId('location')).toHaveTextContent(
      '/admin/organization?page=1&per_page=10'
    );
    await waitFor(
      () => expect(lastQueryParams()).toEqual({ page: 1, per_page: 10, name: 'acme' }),
      { timeout: 2000 }
    );
  });
});
