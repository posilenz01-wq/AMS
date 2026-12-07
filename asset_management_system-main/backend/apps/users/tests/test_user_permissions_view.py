"""
Tests for the UserPermissionsView API.
"""

import uuid
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import User, Role, UserRoleAssignment, Permission, RolePermission
from apps.company.models import Company


class UserPermissionsViewTests(APITestCase):
    """
    Test cases for the UserPermissionsView API.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            description="Test Company Description"
        )
        
        # Create another company for cross-company tests
        self.other_company = Company.objects.create(
            name="Other Company",
            description="Other Company Description"
        )
        
        # Create a user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            company=self.company
        )
        
        # Create target user to get permissions for
        self.target_user = User.objects.create_user(
            email="target@example.com",
            password="targetpassword",
            first_name="Target",
            last_name="User",
            company=self.company
        )
        
        # Create user from different company
        self.other_company_user = User.objects.create_user(
            email="other@example.com",
            password="otherpassword",
            first_name="Other",
            last_name="User",
            company=self.other_company
        )
        
        # Create permissions
        self.permission1 = Permission.objects.create(
            name="View Assets",
            description="Permission to view assets",
            action="view",
            entity_type="asset"
        )
        
        self.permission2 = Permission.objects.create(
            name="Edit Assets",
            description="Permission to edit assets",
            action="edit",
            entity_type="asset"
        )
        
        self.permission3 = Permission.objects.create(
            name="View Users",
            description="Permission to view users",
            action="view",
            entity_type="user"
        )
        
        # Create roles
        self.role1 = Role.objects.create(
            name="Asset Viewer",
            description="Can view assets",
            company=self.company,
            is_system_role=False,
            role_type="custom"
        )
        
        self.role2 = Role.objects.create(
            name="Asset Editor",
            description="Can edit assets",
            company=self.company,
            is_system_role=False,
            role_type="custom"
        )
        
        # Create role permissions
        RolePermission.objects.create(
            role=self.role1,
            permission=self.permission1,
            company=self.company,
            created_by=self.user
        )
        
        RolePermission.objects.create(
            role=self.role2,
            permission=self.permission2,
            company=self.company,
            created_by=self.user
        )
        
        RolePermission.objects.create(
            role=self.role2,
            permission=self.permission3,
            company=self.company,
            created_by=self.user
        )
        
        # Assign roles to target user
        UserRoleAssignment.objects.create(user=self.target_user, role=self.role1)
        UserRoleAssignment.objects.create(user=self.target_user, role=self.role2)
        
        # Authenticate the user
        self.client.force_authenticate(user=self.user)
        
        # URL for getting user permissions
        self.url = reverse('user-permissions', kwargs={'user_id': self.target_user.id})

    def test_get_user_permissions_success(self):
        """
        Test successfully fetching permissions for a user in the same company.
        """
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)  # 3 permissions from 2 roles
        
        # Check that all permissions are returned
        permission_names = [perm['permission']['name'] for perm in response.data]
        self.assertIn('View Assets', permission_names)
        self.assertIn('Edit Assets', permission_names)
        self.assertIn('View Users', permission_names)

    def test_get_user_permissions_different_company(self):
        """
        Test attempting to fetch permissions for a user from a different company (should return 404).
        """
        url = reverse('user-permissions', kwargs={'user_id': self.other_company_user.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_user_permissions_nonexistent_user(self):
        """
        Test attempting to fetch permissions for a non-existent user (should return 404).
        """
        url = reverse('user-permissions', kwargs={'user_id': uuid.uuid4()})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_user_permissions_aggregated_from_multiple_roles(self):
        """
        Test verifying permissions are correctly aggregated from multiple roles.
        """
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify we get permissions from both roles
        role_names = [perm['role']['name'] for perm in response.data]
        self.assertIn('Asset Viewer', role_names)
        self.assertIn('Asset Editor', role_names)
        
        # Verify specific permission-role combinations
        permission_role_pairs = [(perm['permission']['name'], perm['role']['name']) for perm in response.data]
        self.assertIn(('View Assets', 'Asset Viewer'), permission_role_pairs)
        self.assertIn(('Edit Assets', 'Asset Editor'), permission_role_pairs)
        self.assertIn(('View Users', 'Asset Editor'), permission_role_pairs)

    def test_get_user_permissions_no_roles(self):
        """
        Test getting permissions for a user with no assigned roles.
        """
        # Create user with no roles
        user_no_roles = User.objects.create_user(
            email="noroles@example.com",
            password="password",
            first_name="No",
            last_name="Roles",
            company=self.company
        )
        
        url = reverse('user-permissions', kwargs={'user_id': user_no_roles.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_get_user_permissions_unauthorized(self):
        """
        Test handling unauthorized access attempts.
        """
        # Remove authentication
        self.client.force_authenticate(user=None)
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)