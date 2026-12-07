# Test Checklist for US-ALM-01: Create New Asset Record

## Authentication and Access Control
- [ ] Verify Asset Manager can access asset creation form
- [ ] Verify non-Asset Manager cannot access asset creation form
- [ ] Verify direct URL access is protected for unauthorized users
- [ ] Verify session timeout redirects to login page

## Navigation and UI Elements
- [ ] Verify navigation path to asset creation form is clear and intuitive
- [ ] Verify all form fields are properly labeled
- [ ] Verify required fields are clearly marked
- [ ] Verify form layout is responsive and works on different screen sizes
- [ ] Verify tab order is logical for keyboard navigation
- [ ] Verify form elements follow UI/UX guidelines and design specifications

## Form Fields Presence
- [ ] Verify name field is present
- [ ] Verify description field is present
- [ ] Verify type field is present (dropdown or text)
- [ ] Verify purchase date field is present (date picker)
- [ ] Verify cost field is present
- [ ] Verify vendor field is present
- [ ] Verify manufacturer field is present
- [ ] Verify model field is present
- [ ] Verify serial number field is present
- [ ] Verify document upload section is present
- [ ] Verify submit button is present
- [ ] Verify cancel button is present

## Form Validation
- [ ] Verify validation for empty required fields
- [ ] Verify validation messages are clear and specific
- [ ] Verify validation for name field (max length, allowed characters)
- [ ] Verify validation for description field (max length)
- [ ] Verify validation for type field (if dropdown, valid selection)
- [ ] Verify validation for purchase date field (valid date format, not future date)
- [ ] Verify validation for cost field (numeric, positive, within reasonable range)
- [ ] Verify validation for vendor field (max length, allowed characters)
- [ ] Verify validation for manufacturer field (max length, allowed characters)
- [ ] Verify validation for model field (max length, allowed characters)
- [ ] Verify validation for serial number field (format, uniqueness)
- [ ] Verify validation happens on blur (when leaving a field)
- [ ] Verify validation happens on form submission
- [ ] Verify submit button is disabled when form has validation errors (if applicable)

## Document Upload
- [ ] Verify file selection dialog opens
- [ ] Verify allowed file types can be selected
- [ ] Verify disallowed file types are rejected
- [ ] Verify file size limits are enforced
- [ ] Verify upload progress indicator is shown
- [ ] Verify successful upload indication
- [ ] Verify error messages for failed uploads
- [ ] Verify multiple file upload (if supported)
- [ ] Verify uploaded file can be removed before submission

## Form Submission
- [ ] Verify form submits successfully with minimum required fields
- [ ] Verify form submits successfully with all fields filled
- [ ] Verify loading indicator during submission
- [ ] Verify appropriate error handling for submission failures
- [ ] Verify network error handling
- [ ] Verify server error handling
- [ ] Verify duplicate serial number is rejected
- [ ] Verify confirmation message after successful submission
- [ ] Verify redirection after successful submission

## Cancel Functionality
- [ ] Verify cancel button clears form or navigates away
- [ ] Verify confirmation prompt before canceling (if applicable)
- [ ] Verify no data is saved when canceling

## API Functionality
- [ ] Verify API endpoint accepts valid requests
- [ ] Verify API endpoint rejects requests with missing required fields
- [ ] Verify API endpoint rejects requests with invalid data types
- [ ] Verify API endpoint rejects requests with invalid authentication
- [ ] Verify API response format for successful requests
- [ ] Verify API response format for failed requests
- [ ] Verify API handles file uploads correctly

## Database Verification
- [ ] Verify asset record is created in database
- [ ] Verify all fields are saved correctly
- [ ] Verify status is set to "New"
- [ ] Verify created_at and updated_at timestamps
- [ ] Verify document paths are saved correctly
- [ ] Verify database constraints (e.g., unique serial number)

## Integration with Other Features
- [ ] Verify new asset appears in asset list
- [ ] Verify new asset details page displays correctly
- [ ] Verify asset can be found via search functionality
- [ ] Verify asset appears in relevant reports
- [ ] Verify asset lifecycle workflow starts correctly

## Performance
- [ ] Verify form loads within acceptable time
- [ ] Verify form submission completes within acceptable time
- [ ] Verify document upload performs within acceptable time
- [ ] Verify system handles multiple concurrent asset creations

## Security
- [ ] Verify form is protected against CSRF attacks
- [ ] Verify input sanitization to prevent XSS
- [ ] Verify file upload security (no executable files)
- [ ] Verify proper error messages (not revealing system details)
- [ ] Verify sensitive data is not exposed in responses

## Accessibility
- [ ] Verify form is navigable via keyboard
- [ ] Verify form works with screen readers
- [ ] Verify color contrast meets accessibility standards
- [ ] Verify error messages are accessible
- [ ] Verify required field indicators are accessible

## Browser Compatibility
- [ ] Verify functionality in Chrome
- [ ] Verify functionality in Firefox
- [ ] Verify functionality in Safari
- [ ] Verify functionality in Edge
- [ ] Verify functionality on mobile browsers (if applicable)

## Edge Cases
- [ ] Verify handling of very long text inputs
- [ ] Verify handling of special characters in text fields
- [ ] Verify handling of decimal values in cost field
- [ ] Verify handling of different date formats
- [ ] Verify handling of very large file uploads
- [ ] Verify handling of slow network connections
- [ ] Verify handling of session timeout during form submission

## Notes and Observations
- 
- 
- 

## Defects Found
- 
- 
- 

## Tester Information
- **Tester Name**: 
- **Test Date**: 
- **Test Environment**: