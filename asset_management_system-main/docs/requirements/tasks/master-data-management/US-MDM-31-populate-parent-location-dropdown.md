# US-MDM-31: Populate Parent Location Dropdown in Create Location Form

## Frontend Component Update

### 1. Location Create Component (/locations/create)
#### Component Structure
- [ ] Update `LocationForm.tsx` in `frontend/src/components/locations/LocationForm/`
- [ ] Ensure Parent Location dropdown is present in the form
- [ ] Integrate dropdown using Material-UI Select or Autocomplete
- [ ] Display fallback "No parent locations available" if list is empty

#### API Integration
- [ ] Use the API endpoint to fetch locations:
  ```
  GET http://localhost:3000/api/v1/assets/locations/?site_id=&page=1&page_size=25&sort_by=name&sort_order=asc
  ```
- [ ] Fetch and filter only `active: true` locations
- [ ] Sort locations alphabetically by `name`
- [ ] Populate dropdown with filtered location names
- [ ] Update form model when a location is selected
- [ ] Handle loading and error states gracefully

### 2. Form Validation and Logic
- [ ] Validate the selected parent location (optional field)
- [ ] Prevent self-reference if creating hierarchical relationships
- [ ] Ensure value binding to form submission payload

## Testing

### Unit Tests
- [ ] Test rendering of Parent Location dropdown
- [ ] Test dropdown data fetch and display logic
- [ ] Validate selection behavior and form state update
- [ ] Mock API call and handle error scenarios

### Integration Tests
- [ ] Simulate complete form submission with parent location
- [ ] Verify correct data format sent to API
- [ ] Test fallback rendering when no parent locations exist

## Performance and Optimization
- [ ] Debounce dropdown API call if needed
- [ ] Cache fetched locations if applicable

## Accessibility and Responsiveness
- [ ] Ensure dropdown is keyboard navigable
- [ ] Add proper aria labels for accessibility
- [ ] Test mobile responsiveness of dropdown

## Documentation
- [ ] Update component README if structure changed
- [ ] Add inline documentation for dropdown logic
- [ ] Document API usage and parameters

## Notes
- Screenshot reference: `/assets/004c767e-4d5a-48d2-87c6-5ed5a303a1c5.png`
