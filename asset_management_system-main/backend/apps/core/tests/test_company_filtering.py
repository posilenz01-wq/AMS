"""
Tests for company-specific data filtering.
"""

import uuid
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.core.company_context import company_context, get_current_company_id
from apps.core.permissions.company_permissions import SameCompanyPermission, CompanyFilterBackend
from apps.company.models import Company

User = get_user_model()


class TestModel:
    """
    Test model for company filtering tests.
    """
    
    def __init__(self, company_id=None):
        self.company_id = company_id


class TestView(APIView):
    """
    Test view for company filtering tests.
    """
    
    permission_classes = [SameCompanyPermission]
    
    def get(self, request):
        return Response({"success": True})
    
    def post(self, request):
        return Response({"success": True})


class CompanyContextTests(TestCase):
    """
    Tests for the company context manager.
    """
    
    def test_company_context_manager(self):
        """
        Test that the company context manager sets and clears the company ID.
        """
        # Initially, no company ID is set
        self.assertIsNone(get_current_company_id())
        
        # Set company ID using context manager
        company_id = uuid.uuid4()
        with company_context(company_id):
            self.assertEqual(get_current_company_id(), company_id)
            
            # Nested context manager
            company_id2 = uuid.uuid4()
            with company_context(company_id2):
                self.assertEqual(get_current_company_id(), company_id2)
            
            # After nested context, original company ID should be restored
            self.assertEqual(get_current_company_id(), company_id)
        
        # After context, company ID should be cleared
        self.assertIsNone(get_current_company_id())


class SameCompanyPermissionTests(TestCase):
    """
    Tests for the SameCompanyPermission class.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.factory = APIRequestFactory()
        self.view = TestView.as_view()
        
        # Create companies
        self.company1_id = uuid.uuid4()
        self.company2_id = uuid.uuid4()
        
        # Create users
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='password',
            company_id=self.company1_id
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='password',
            company_id=self.company2_id
        )
    
    def test_has_permission_same_company(self):
        """
        Test that users can access resources from the same company.
        """
        request = self.factory.post('/test/')
        request.company_id = self.company1_id
        force_authenticate(request, user=self.user1)
        
        response = self.view(request)
        self.assertEqual(response.status_code, 200)
    
    def test_has_permission_different_company(self):
        """
        Test that users cannot access resources from a different company.
        """
        request = self.factory.post('/test/')
        request.company_id = self.company1_id
        force_authenticate(request, user=self.user2)
        
        response = self.view(request)
        self.assertEqual(response.status_code, 403)
    
    def test_has_object_permission_same_company(self):
        """
        Test that users can access objects from the same company.
        """
        permission = SameCompanyPermission()
        request = self.factory.post('/test/')
        request.user = self.user1
        
        obj = TestModel(company_id=self.company1_id)
        
        self.assertTrue(permission.has_object_permission(request, None, obj))
    
    def test_has_object_permission_different_company(self):
        """
        Test that users cannot access objects from a different company.
        """
        permission = SameCompanyPermission()
        request = self.factory.post('/test/')
        request.user = self.user1
        
        obj = TestModel(company_id=self.company2_id)
        
        self.assertFalse(permission.has_object_permission(request, None, obj))


class CompanyFilterBackendTests(TestCase):
    """
    Tests for the CompanyFilterBackend class.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.company1_id = uuid.uuid4()
        self.company2_id = uuid.uuid4()
        
        # Create companies
        self.company1 = Company.objects.create(
            name='Company 1',
            company_id=self.company1_id
        )
        
        self.company2 = Company.objects.create(
            name='Company 2',
            company_id=self.company2_id
        )
    
    def test_filter_queryset(self):
        """
        Test that the filter backend filters querysets by company_id.
        """
        filter_backend = CompanyFilterBackend()
        request = RequestFactory().get('/')
        
        # Test with company1_id
        with company_context(self.company1_id):
            queryset = Company.objects.all()
            filtered_queryset = filter_backend.filter_queryset(request, queryset, None)
            
            self.assertEqual(filtered_queryset.count(), 1)
            self.assertEqual(filtered_queryset.first().company_id, self.company1_id)
        
        # Test with company2_id
        with company_context(self.company2_id):
            queryset = Company.objects.all()
            filtered_queryset = filter_backend.filter_queryset(request, queryset, None)
            
            self.assertEqual(filtered_queryset.count(), 1)
            self.assertEqual(filtered_queryset.first().company_id, self.company2_id)