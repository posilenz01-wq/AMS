
# Reader Authentication and Security - Backend Tasks

## Overview

This document outlines the backend tasks required to implement the Reader Authentication and Security functionality. The implementation will allow System Administrators to configure authentication keys for RFID readers, ensuring that only authorized devices can connect to the system and transmit data securely.

## User Story Reference

**Reader Authentication and Security**

As a System Administrator, I want to configure authentication keys for RFID readers, so that only authorized devices can connect to the system and transmit data securely.

## Backend Tasks

### Database Changes

1. **Update Reader Model**
   - Add security-related fields to the Reader model:
     ```python
     class Reader(models.Model):
         # Existing fields...
         
         # Security fields
         auth_key = models.CharField(
             max_length=255,
             verbose_name='Authentication Key',
             help_text='Encrypted authentication key for the reader'
         )
         auth_key_created_at = models.DateTimeField(
             auto_now_add=True,
             verbose_name='Auth Key Created At'
         )
         auth_key_expires_at = models.DateTimeField(
             null=True,
             blank=True,
             verbose_name='Auth Key Expires At'
         )
         last_auth_time = models.DateTimeField(
             null=True,
             blank=True,
             verbose_name='Last Authentication Time'
         )
         is_revoked = models.BooleanField(
             default=False,
             verbose_name='Is Revoked'
         )
         revoked_at = models.DateTimeField(
             null=True,
             blank=True,
             verbose_name='Revoked At'
         )
         revoked_reason = models.CharField(
             max_length=255,
             null=True,
             blank=True,
             verbose_name='Revocation Reason'
         )
         
         # Methods for key management
         def generate_auth_key(self, expires_in_days=None):
             """Generate a new authentication key for the reader."""
             import secrets
             import base64
             from django.utils import timezone
             
             # Generate a secure random key
             key = secrets.token_bytes(32)
             key_b64 = base64.b64encode(key).decode('utf-8')
             
             # Encrypt the key before storing
             from django.conf import settings
             from cryptography.fernet import Fernet
             
             f = Fernet(settings.ENCRYPTION_KEY)
             encrypted_key = f.encrypt(key_b64.encode('utf-8'))
             
             # Update the reader
             self.auth_key = encrypted_key.decode('utf-8')
             self.auth_key_created_at = timezone.now()
             
             # Set expiration if specified
             if expires_in_days:
                 self.auth_key_expires_at = timezone.now() + timezone.timedelta(days=expires_in_days)
             else:
                 self.auth_key_expires_at = None
             
             self.is_revoked = False
             self.revoked_at = None
             self.revoked_reason = None
             
             self.save(update_fields=[
                 'auth_key', 'auth_key_created_at', 'auth_key_expires_at',
                 'is_revoked', 'revoked_at', 'revoked_reason'
             ])
             
             # Return the unencrypted key to be shared with the reader
             return key_b64
         
         def verify_auth_key(self, provided_key):
             """Verify if the provided key matches the stored key."""
             if self.is_revoked:
                 return False
             
             # Check if key is expired
             from django.utils import timezone
             if self.auth_key_expires_at and self.auth_key_expires_at < timezone.now():
                 return False
             
             # Decrypt the stored key
             from django.conf import settings
             from cryptography.fernet import Fernet
             
             f = Fernet(settings.ENCRYPTION_KEY)
             try:
                 decrypted_key = f.decrypt(self.auth_key.encode('utf-8')).decode('utf-8')
                 
                 # Compare with provided key
                 if decrypted_key == provided_key:
                     # Update last authentication time
                     self.last_auth_time = timezone.now()
                     self.save(update_fields=['last_auth_time'])
                     return True
                 
                 return False
             except Exception:
                 return False
         
         def revoke_auth_key(self, reason=None):
             """Revoke the authentication key."""
             from django.utils import timezone
             
             self.is_revoked = True
             self.revoked_at = timezone.now()
             self.revoked_reason = reason
             
             self.save(update_fields=['is_revoked', 'revoked_at', 'revoked_reason'])
     ```
   - Create and run a migration to apply the database changes

2. **Create Authentication Attempt Model**
   - Create a model to track authentication attempts:
     ```python
     class ReaderAuthAttempt(models.Model):
         reader = models.ForeignKey(
             'Reader',
             on_delete=models.CASCADE,
             related_name='auth_attempts',
             verbose_name='Reader',
             null=True,
             blank=True
         )
         device_id = models.CharField(
             max_length=100,
             verbose_name='Device ID'
         )
         ip_address = models.GenericIPAddressField(
             verbose_name='IP Address'
         )
         timestamp = models.DateTimeField(
             auto_now_add=True,
             verbose_name='Timestamp'
         )
         success = models.BooleanField(
             default=False,
             verbose_name='Success'
         )
         failure_reason = models.CharField(
             max_length=255,
             null=True,
             blank=True,
             verbose_name='Failure Reason'
         )
         
         class Meta:
             ordering = ['-timestamp']
             verbose_name = 'Reader Authentication Attempt'
             verbose_name_plural = 'Reader Authentication Attempts'
             indexes = [
                 models.Index(fields=['device_id']),
                 models.Index(fields=['ip_address']),
                 models.Index(fields=['timestamp']),
                 models.Index(fields=['success']),
             ]
     ```
   - Create and run a migration to create the database table

### API Endpoints

1. **Reader Authentication API**
   - Create an API endpoint for reader authentication:
     ```python
     class ReaderAuthenticationView(APIView):
         permission_classes = []  # No authentication required for this endpoint
         
         def post(self, request):
             device_id = request.data.get('device_id')
             auth_key = request.data.get('auth_key')
             
             if not device_id or not auth_key:
                 return Response(
                     {'error': 'Device ID and authentication key are required'},
                     status=status.HTTP_400_BAD_REQUEST
                 )
             
             # Get client IP
             x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
             if x_forwarded_for:
                 ip_address = x_forwarded_for.split(',')[0]
             else:
                 ip_address = request.META.get('REMOTE_ADDR')
             
             # Try to find the reader
             try:
                 reader = Reader.objects.get(device_id=device_id)
                 
                 # Verify the authentication key
                 if reader.verify_auth_key(auth_key):
                     # Log successful authentication
                     ReaderAuthAttempt.objects.create(
                         reader=reader,
                         device_id=device_id,
                         ip_address=ip_address,
                         success=True
                     )
                     
                     # Return success response with reader details
                     return Response({
                         'success': True,
                         'reader_id': reader.id,
                         'reader_name': reader.name,
                         'reader_type': reader.reader_type,
                         'location_id': reader.location_id,
                     })
                 else:
                     # Log failed authentication
                     failure_reason = 'Invalid authentication key'
                     if reader.is_revoked:
                         failure_reason = 'Authentication key revoked'
                     elif reader.auth_key_expires_at and reader.auth_key_expires_at < timezone.now():
                         failure_reason = 'Authentication key expired'
                     
                     ReaderAuthAttempt.objects.create(
                         reader=reader,
                         device_id=device_id,
                         ip_address=ip_address,
                         success=False,
                         failure_reason=failure_reason
                     )
                     
                     return Response(
                         {'error': failure_reason},
                         status=status.HTTP_401_UNAUTHORIZED
                     )
             except Reader.DoesNotExist:
                 # Log failed authentication
                 ReaderAuthAttempt.objects.create(
                     reader=None,
                     device_id=device_id,
                     ip_address=ip_address,
                     success=False,
                     failure_reason='Unknown device ID'
                 )
                 
                 return Response(
                     {'error': 'Unknown device ID'},
                     status=status.HTTP_401_UNAUTHORIZED
                 )
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/authenticate/', ReaderAuthenticationView.as_view(), name='reader-authenticate'),
     ```

2. **Reader Key Management API**
   - Create an API endpoint for generating authentication keys:
     ```python
     class ReaderKeyGenerationView(APIView):
         permission_classes = [IsAuthenticated, IsAdminUser]
         
         def post(self, request, reader_id):
             try:
                 reader = Reader.objects.get(id=reader_id)
                 
                 # Get expiration days from request
                 expires_in_days = request.data.get('expires_in_days')
                 if expires_in_days:
                     try:
                         expires_in_days = int(expires_in_days)
                     except ValueError:
                         return Response(
                             {'error': 'expires_in_days must be a number'},
                             status=status.HTTP_400_BAD_REQUEST
                         )
                 
                 # Generate new key
                 auth_key = reader.generate_auth_key(expires_in_days)
                 
                 # Log the key generation
                 from django.contrib.admin.models import LogEntry, CHANGE
                 from django.contrib.contenttypes.models import ContentType
                 
                 LogEntry.objects.create(
                     user=request.user,
                     content_type=ContentType.objects.get_for_model(Reader),
                     object_id=reader.id,
                     object_repr=str(reader),
                     action_flag=CHANGE,
                     change_message='Generated new authentication key'
                 )
                 
                 return Response({
                     'success': True,
                     'auth_key': auth_key,
                     'created_at': reader.auth_key_created_at,
                     'expires_at': reader.auth_key_expires_at,
                 })
             except Reader.DoesNotExist:
                 return Response(
                     {'error': 'Reader not found'},
                     status=status.HTTP_404_NOT_FOUND
                 )
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/<int:reader_id>/generate-key/', ReaderKeyGenerationView.as_view(), name='reader-generate-key'),
     ```

3. **Reader Key Revocation API**
   - Create an API endpoint for revoking authentication keys:
     ```python
     class ReaderKeyRevocationView(APIView):
         permission_classes = [IsAuthenticated, IsAdminUser]
         
         def post(self, request, reader_id):
             try:
                 reader = Reader.objects.get(id=reader_id)
                 
                 # Get revocation reason from request
                 reason = request.data.get('reason')
                 
                 # Revoke the key
                 reader.revoke_auth_key(reason)
                 
                 # Log the key revocation
                 from django.contrib.admin.models import LogEntry, CHANGE
                 from django.contrib.contenttypes.models import ContentType
                 
                 LogEntry.objects.create(
                     user=request.user,
                     content_type=ContentType.objects.get_for_model(Reader),
                     object_id=reader.id,
                     object_repr=str(reader),
                     action_flag=CHANGE,
                     change_message=f'Revoked authentication key: {reason}'
                 )
                 
                 return Response({
                     'success': True,
                     'revoked_at': reader.revoked_at,
                     'revoked_reason': reader.revoked_reason,
                 })
             except Reader.DoesNotExist:
                 return Response(
                     {'error': 'Reader not found'},
                     status=status.HTTP_404_NOT_FOUND
                 )
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/<int:reader_id>/revoke-key/', ReaderKeyRevocationView.as_view(), name='reader-revoke-key'),
     ```

4. **Authentication Attempts API**
   - Create an API endpoint for retrieving authentication attempts:
     ```python
     class ReaderAuthAttemptsView(generics.ListAPIView):
         serializer_class = ReaderAuthAttemptSerializer
         permission_classes = [IsAuthenticated, IsAdminUser]
         filter_backends = [DjangoFilterBackend, OrderingFilter]
         filterset_fields = ['reader', 'device_id', 'ip_address', 'success']
         ordering_fields = ['timestamp']
         ordering = ['-timestamp']
         
         def get_queryset(self):
             queryset = ReaderAuthAttempt.objects.all()
             
             # Filter by reader ID if provided in URL
             reader_id = self.kwargs.get('reader_id')
             if reader_id:
                 queryset = queryset.filter(reader_id=reader_id)
             
             # Filter by date range
             start_date = self.request.query_params.get('start_date')
             end_date = self.request.query_params.get('end_date')
             
             if start_date:
                 try:
                     start_date = parse_datetime(start_date)
                     queryset = queryset.filter(timestamp__gte=start_date)
                 except ValueError:
                     pass
             
             if end_date:
                 try:
                     end_date = parse_datetime(end_date)
                     queryset = queryset.filter(timestamp__lte=end_date)
                 except ValueError:
                     pass
             
             return queryset
     ```
   - Create a serializer for the ReaderAuthAttempt model:
     ```python
     class ReaderAuthAttemptSerializer(serializers.ModelSerializer):
         reader_name = serializers.StringRelatedField(source='reader.name', read_only=True)
         
         class Meta:
             model = ReaderAuthAttempt
             fields = [
                 'id', 'reader', 'reader_name', 'device_id', 'ip_address',
                 'timestamp', 'success', 'failure_reason'
             ]
             read_only_fields = fields
     ```
   - Add the URL patterns:
     ```python
     path('api/reader-auth-attempts/', ReaderAuthAttemptsView.as_view(), name='reader-auth-attempts-list'),
     path('api/readers/<int:reader_id>/auth-attempts/', ReaderAuthAttemptsView.as_view(), name='reader-auth-attempts'),
     ```

### Security Implementation

1. **Encryption Configuration**
   - Add encryption key to settings:
     ```python
     # settings.py
     
     # Generate a key with: from cryptography.fernet import Fernet; Fernet.generate_key()
     ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', 'your-fallback-key-here')
     ```
   - Create a utility function for encryption/decryption:
     ```python
     # utils/encryption.py
     
     from cryptography.fernet import Fernet
     from django.conf import settings
     
     def encrypt_text(text):
         """Encrypt text using the configured encryption key."""
         f = Fernet(settings.ENCRYPTION_KEY)
         return f.encrypt(text.encode('utf-8')).decode('utf-8')
     
     def decrypt_text(encrypted_text):
         """Decrypt text using the configured encryption key."""
         f = Fernet(settings.ENCRYPTION_KEY)
         return f.decrypt(encrypted_text.encode('utf-8')).decode('utf-8')
     ```

2. **Authentication Middleware**
   - Create middleware to handle reader authentication:
     ```python
     # middleware/reader_auth.py
     
     class ReaderAuthenticationMiddleware:
         def __init__(self, get_response):
             self.get_response = get_response
         
         def __call__(self, request):
             # Only process requests to the reader data API
             if request.path.startswith('/api/reader-data/'):
                 # Check for authentication headers
                 device_id = request.headers.get('X-Reader-ID')
                 auth_key = request.headers.get('X-Reader-Auth')
                 
                 if not device_id or not auth_key:
                     return JsonResponse(
                         {'error': 'Authentication required'},
                         status=401
                     )
                 
                 # Try to authenticate the reader
                 try:
                     reader = Reader.objects.get(device_id=device_id)
                     
                     if not reader.verify_auth_key(auth_key):
                         # Log failed authentication
                         ReaderAuthAttempt.objects.create(
                             reader=reader,
                             device_id=device_id,
                             ip_address=get_client_ip(request),
                             success=False,
                             failure_reason='Invalid authentication key'
                         )
                         
                         return JsonResponse(
                             {'error': 'Authentication failed'},
                             status=401
                         )
                     
                     # Authentication successful, attach reader to request
                     request.reader = reader
                     
                 except Reader.DoesNotExist:
                     # Log failed authentication
                     ReaderAuthAttempt.objects.create(
                         reader=None,
                         device_id=device_id,
                         ip_address=get_client_ip(request),
                         success=False,
                         failure_reason='Unknown device ID'
                     )
                     
                     return JsonResponse(
                         {'error': 'Unknown device'},
                         status=401
                     )
             
             return self.get_response(request)
         
         def get_client_ip(request):
             x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
             if x_forwarded_for:
                 return x_forwarded_for.split(',')[0]
             return request.META.get('REMOTE_ADDR')
     ```
   - Add the middleware to settings:
     ```python
     # settings.py
     
     MIDDLEWARE = [
         # Existing middleware...
         'path.to.middleware.reader_auth.ReaderAuthenticationMiddleware',
     ]
     ```

3. **Rate Limiting**
   - Implement rate limiting for authentication attempts:
     ```python
     # settings.py
     
     INSTALLED_APPS = [
         # Existing apps...
         'django_ratelimit',
     ]
     
     # Rate limiting settings
     RATELIMIT_ENABLE = True
     RATELIMIT_USE_CACHE = 'default'
     RATELIMIT_VIEW = 'path.to.views.ratelimit_view'
     ```
   - Create a rate limit view:
     ```python
     # views/ratelimit_view.py
     
     from django.http import JsonResponse
     
     def ratelimit_view(request, exception):
         return JsonResponse(
             {'error': 'Too many requests. Please try again later.'},
             status=429
         )
     ```
   - Apply rate limiting to the authentication view:
     ```python
     from django_ratelimit.decorators import ratelimit
     
     class ReaderAuthenticationView(APIView):
         permission_classes = []
         
         @ratelimit(key='ip', rate='10/m', method='POST')
         def post(self, request):
             # Existing code...
     ```

### Admin Interface

1. **Reader Admin Enhancement**
   - Update the Reader admin to include security features:
     ```python
     @admin.register(Reader)
     class ReaderAdmin(admin.ModelAdmin):
         # Existing fields...
         list_display = [
             # Existing fields...
             'last_auth_time',
             'is_revoked',
         ]
         list_filter = [
             # Existing filters...
             'is_revoked',
             ('last_auth_time', admin.DateFieldListFilter),
         ]
         readonly_fields = [
             # Existing fields...
             'auth_key_created_at',
             'auth_key_expires_at',
             'last_auth_time',
             'is_revoked',
             'revoked_at',
             'revoked_reason',
         ]
         fieldsets = [
             # Existing fieldsets...
             ('Security', {
                 'fields': [
                     'auth_key_created_at',
                     'auth_key_expires_at',
                     'last_auth_time',
                     'is_revoked',
                     'revoked_at',
                     'revoked_reason',
                 ],
                 'classes': ['collapse'],
             }),
         ]
         
         def get_urls(self):
             urls = super().get_urls()
             custom_urls = [
                 path(
                     '<path:object_id>/generate-key/',
                     self.admin_site.admin_view(self.generate_key_view),
                     name='reader_generate_key',
                 ),
                 path(
                     '<path:object_id>/revoke-key/',
                     self.admin_site.admin_view(self.revoke_key_view),
                     name='reader_revoke_key',
                 ),
             ]
             return custom_urls + urls
         
         def generate_key_view(self, request, object_id):
             # Implementation for generating a key in the admin
             pass
         
         def revoke_key_view(self, request, object_id):
             # Implementation for revoking a key in the admin
             pass
     ```

2. **Authentication Attempts Admin**
   - Create an admin interface for authentication attempts:
     ```python
     @admin.register(ReaderAuthAttempt)
     class ReaderAuthAttemptAdmin(admin.ModelAdmin):
         list_display = [
             'reader', 'device_id', 'ip_address', 'timestamp', 'success', 'failure_reason'
         ]
         list_filter = [
             'success',
             ('timestamp', admin.DateFieldListFilter),
             'reader',
         ]
         search_fields = ['device_id', 'ip_address', 'failure_reason']
         date_hierarchy = 'timestamp'
         readonly_fields = [
             'reader', 'device_id', 'ip_address', 'timestamp', 'success', 'failure_reason'
         ]
         
         def has_add_permission(self, request):
             return False
         
         def has_change_permission(self, request, obj=None):
             return False
     ```

### Testing

1. **Model Tests**
   - Write tests for the authentication key management:
     ```python
     class ReaderAuthenticationTest(TestCase):
         def setUp(self):
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 # Other required fields...
             )
         
         def test_generate_auth_key(self):
             # Generate a key without expiration
             key = self.reader.generate_auth_key()
             self.assertIsNotNone(key)
             self.assertIsNotNone(self.reader.auth_key)
             self.assertIsNotNone(self.reader.auth_key_created_at)
             self.assertIsNone(self.reader.auth_key_expires_at)
             self.assertFalse(self.reader.is_revoked)
             
             # Verify the key
             self.assertTrue(self.reader.verify_auth_key(key))
             
             # Generate a key with expiration
             key = self.reader.generate_auth_key(expires_in_days=30)
             self.assertIsNotNone(key)
             self.assertIsNotNone(self.reader.auth_key_expires_at)
             
             # Verify the key
             self.assertTrue(self.reader.verify_auth_key(key))
         
         def test_revoke_auth_key(self):
             # Generate a key
             key = self.reader.generate_auth_key()
             
             # Revoke the key
             self.reader.revoke_auth_key('Test revocation')
             self.assertTrue(self.reader.is_revoked)
             self.assertIsNotNone(self.reader.revoked_at)
             self.assertEqual(self.reader.revoked_reason, 'Test revocation')
             
             # Verify the key (should fail)
             self.assertFalse(self.reader.verify_auth_key(key))
         
         def test_expired_key(self):
             # Generate a key with expiration in the past
             from django.utils import timezone
             
             key = self.reader.generate_auth_key()
             self.reader.auth_key_expires_at = timezone.now() - timezone.timedelta(days=1)
             self.reader.save()
             
             # Verify the key (should fail)
             self.assertFalse(self.reader.verify_auth_key(key))
     ```

2. **API Tests**
   - Write tests for the authentication API:
     ```python
     class ReaderAuthenticationAPITest(APITestCase):
         def setUp(self):
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 # Other required fields...
             )
             self.auth_key = self.reader.generate_auth_key()
             
             # Create an admin user for testing admin APIs
             self.admin_user = User.objects.create_superuser(
                 username='admin',
                 email='admin@example.com',
                 password='adminpassword'
             )
         
         def test_reader_authentication(self):
             # Test successful authentication
             response = self.client.post('/api/readers/authenticate/', {
                 'device_id': 'TEST-001',
                 'auth_key': self.auth_key,
             })
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertTrue(response.data['success'])
             self.assertEqual(response.data['reader_id'], self.reader.id)
             
             # Test authentication with invalid key
             response = self.client.post('/api/readers/authenticate/', {
                 'device_id': 'TEST-001',
                 'auth_key': 'invalid-key',
             })
             self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
             
             # Test authentication with unknown device ID
             response = self.client.post('/api/readers/authenticate/', {
                 'device_id': 'UNKNOWN-ID',
                 'auth_key': self.auth_key,
             })
             self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
             
             # Test authentication with missing parameters
             response = self.client.post('/api/readers/authenticate/', {
                 'device_id': 'TEST-001',
             })
             self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
         
         def test_key_generation_api(self):
             # Authenticate as admin
             self.client.force_authenticate(user=self.admin_user)
             
             # Test key generation
             response = self.client.post(f'/api/readers/{self.reader.id}/generate-key/', {
                 'expires_in_days': 30,
             })
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertTrue(response.data['success'])
             self.assertIsNotNone(response.data['auth_key'])
             
             # Test key generation with invalid reader ID
             response = self.client.post('/api/readers/999/generate-key/', {
                 'expires_in_days': 30,
             })
             self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
         
         def test_key_revocation_api(self):
             # Authenticate as admin
             self.client.force_authenticate(user=self.admin_user)
             
             # Test key revocation
             response = self.client.post(f'/api/readers/{self.reader.id}/revoke-key/', {
                 'reason': 'Test revocation',
             })
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertTrue(response.data['success'])
             
             # Verify the key is revoked
             self.reader.refresh_from_db()
             self.assertTrue(self.reader.is_revoked)
             self.assertEqual(self.reader.revoked_reason, 'Test revocation')
             
             # Test key revocation with invalid reader ID
             response = self.client.post('/api/readers/999/revoke-key/', {
                 'reason': 'Test revocation',
             })
             self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
     ```

3. **Integration Tests**
   - Write integration tests for the authentication middleware:
     ```python
     class ReaderAuthMiddlewareTest(TestCase):
         def setUp(self):
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 # Other required fields...
             )
             self.auth_key = self.reader.generate_auth_key()
             
             # Create a test client
             self.client = Client()
         
         def test_middleware_authentication(self):
             # Test request with valid authentication
             response = self.client.get(
                 '/api/reader-data/test/',
                 HTTP_X_READER_ID='TEST-001',
                 HTTP_X_READER_AUTH=self.auth_key
             )
             self.assertNotEqual(response.status_code, 401)
             
             # Test request with invalid authentication
             response = self.client.get(
                 '/api/reader-data/test/',
                 HTTP_X_READER_ID='TEST-001',
                 HTTP_X_READER_AUTH='invalid-key'
             )
             self.assertEqual(response.status_code, 401)
             
             # Test request with missing authentication
             response = self.client.get('/api/reader-data/test/')
             self.assertEqual(response.status_code, 401)
             
             # Test request to non-protected path
             response = self.client.get('/api/other-path/')
             self.assertNotEqual(response.status_code, 401)
     ```

## Dependencies

- Reader registration functionality must be implemented
- Security infrastructure must be in place
- Encryption capabilities must be available

## Assumptions

- The system has a Reader model for storing reader information
- The system has authentication and authorization for admin users
- The system has a logging mechanism for