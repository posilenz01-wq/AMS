# Request Signing and API Key Validation for RFID Middleware

## User Story
As a system administrator, I want to ensure that the RFID middleware's API calls to the Django backend are properly authenticated and verified, so that only legitimate requests from authorized sources are processed.

## Acceptance Criteria
1. The Django backend should validate that requests to `/api/v1/rfid/raw-scan-events/`, `/api/v1/rfid/vehicle-movements/`, and `/api/v1/rfid/asset-movements/` endpoints come from authorized middleware instances
2. Each request should include a cryptographic signature that can be verified by the backend
3. API keys should be securely stored and rotated periodically
4. Failed authentication attempts should be logged and monitored
5. The system should support multiple middleware instances with different API keys

## Backend Tasks

### API Key Management
- [ ] Create a `RFIDMiddlewareClient` model to store middleware client information:
  ```python
  # Fields: client_id, name, api_key, is_active, created_at, last_used_at
  ```
- [ ] Implement API key generation with sufficient entropy (32+ bytes)
- [ ] Create admin interface for managing middleware clients and API keys
- [ ] Implement API key rotation functionality with grace period for old keys
- [ ] Add API key validation middleware for RFID API endpoints

### Request Signing Implementation
- [ ] Create a `SignatureVerifier` class to validate request signatures:
  ```python
  # Methods: verify_signature(request, api_key, timestamp, signature)
  ```
- [ ] Implement HMAC-SHA256 signature verification logic
- [ ] Add timestamp validation to prevent replay attacks (e.g., 5-minute window)
- [ ] Create Django middleware to verify signatures for RFID API endpoints
- [ ] Add signature verification to DRF permission classes for RFID viewsets

### Security Monitoring
- [ ] Implement logging for all authentication failures
- [ ] Create rate limiting for failed authentication attempts
- [ ] Add monitoring alerts for suspicious authentication patterns
- [ ] Create dashboard for API key usage and authentication statistics

### Testing
- [ ] Write unit tests for signature verification logic
- [ ] Write integration tests for API endpoints with signature verification
- [ ] Create test fixtures for middleware client authentication
- [ ] Implement tests for API key rotation scenarios

## Frontend Tasks (RFID Middleware)

### API Client Enhancement
- [ ] Modify `AsyncAPIClient` class to support request signing:
  ```python
  # Add methods: _generate_signature(endpoint, data, timestamp)
  ```
- [ ] Implement HMAC-SHA256 signature generation using the API key
- [ ] Add timestamp to all API requests
- [ ] Update `_get_headers` method to include signature and timestamp

### Configuration Updates
- [ ] Add new environment variables for signature configuration:
  ```
  DJANGO_API_SIGNATURE_ENABLED=true
  DJANGO_API_SIGNATURE_HEADER=X-API-Signature
  DJANGO_API_TIMESTAMP_HEADER=X-API-Timestamp
  ```
- [ ] Update `.env.example` with new environment variables
- [ ] Add documentation for signature configuration

### Request Handling
- [ ] Modify `_make_request` method to include signature in headers
- [ ] Update error handling to properly process authentication errors
- [ ] Implement exponential backoff for authentication failures
- [ ] Add logging for authentication issues

### Testing
- [ ] Write unit tests for signature generation
- [ ] Create integration tests with Django backend
- [ ] Implement tests for error handling scenarios
- [ ] Add tests for configuration validation

## Dependencies & Assumptions
- The Django backend must support HMAC-SHA256 for signature verification
- Secure storage for API keys in both middleware and backend environments
- Network time synchronization between middleware and backend servers
- TLS encryption for all API communications

## Implementation Notes
- The signature should be generated using the following formula:
  ```
  signature = HMAC-SHA256(api_key, method + endpoint + timestamp + body)
  ```
- Timestamps should be in ISO 8601 format with UTC timezone
- API keys should be at least 32 bytes of random data encoded as base64
- All failed authentication attempts should be logged with client IP and timestamp