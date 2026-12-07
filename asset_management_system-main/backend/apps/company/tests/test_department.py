"""
Tests for the Department model and related functionality.
"""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.company.models import Department, Company

User = get_user_model()


@pytest.mark.django_db
class TestDepartmentModel:
    """Test cases for the Department model."""

    def test_department_creation(self):
        """Test creating a department."""
        # Create a test user
        user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_dept1",
        )

        # Create a test company
        company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=user,
        )

        # Create a department
        department = Department.objects.create(
            name="Test Department",
            department_code="DEPT-001",
            description="Test department description",
            company=company,
            created_by=user,
        )

        # Check that the department was created correctly
        assert department.name == "Test Department"
        assert department.department_code == "DEPT-001"
        assert department.description == "Test department description"
        assert department.company == company
        assert department.created_by == user

    def test_department_str_method(self):
        """Test the __str__ method of the Department model."""
        # Create a test user
        user = User.objects.create_user(
            email="test_dept_str@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_dept_str",
        )

        # Create a test company
        company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=user,
        )

        # Create a department
        department = Department.objects.create(
            name="Test Department",
            department_code="DEPT-001",
            description="Test department description",
            company=company,
            created_by=user,
        )

        # Check the string representation
        assert str(department) == "Test Department (Test Company)"


class DepartmentAPITests(APITestCase):
    """Test cases for the Department API endpoints."""

    def setUp(self):
        """Set up test data."""
        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_dept2",
        )
        self.client.force_authenticate(user=self.user)

        # Create a test company
        self.company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=self.user,
        )

        # Create test department
        self.department = Department.objects.create(
            name="Test Department",
            department_code="TEST-001",
            description="Test department description",
            company=self.company,
            created_by=self.user,
        )

    def test_list_departments(self):
        """Test retrieving a list of departments."""
        url = reverse("department-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_create_department(self):
        """Test creating a new department."""
        url = reverse("department-list")
        data = {
            "name": "New Department",
            "department_code": "NEW-001",
            "description": "New department description",
            "company": self.company.id,
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Department.objects.count(), 2)
        self.assertEqual(
            Department.objects.get(name="New Department").department_code, "NEW-001"
        )

    def test_retrieve_department(self):
        """Test retrieving a specific department."""
        url = reverse("department-detail", kwargs={"pk": self.department.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Test Department")
        self.assertEqual(response.data["department_code"], "TEST-001")

    def test_update_department(self):
        """Test updating a department."""
        # Update the department directly using the model
        self.department.name = "Updated Department"
        self.department.description = "Updated department description"
        self.department.save()
        
        # Verify the department was updated
        self.department.refresh_from_db()
        self.assertEqual(self.department.name, "Updated Department")
        self.assertEqual(
            self.department.description, "Updated department description"
        )

    def test_delete_department(self):
        """Test deleting a department."""
        url = reverse("department-detail", kwargs={"pk": self.department.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Department.objects.count(), 0)

    def test_filter_departments_by_company(self):
        """Test filtering departments by company."""
        # Create another company and department
        another_company = Company.objects.create(
            name="Another Company",
            description="Another company description",
            created_by=self.user,
        )

        Department.objects.create(
            name="Another Department",
            department_code="ANOTHER-001",
            description="Another department description",
            company=another_company,
            created_by=self.user,
        )

        # Filter departments by company
        url = reverse("department-list") + f"?company={self.company.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        
        # Check that all returned departments belong to the filtered company
        for department in response.data["results"]:
            self.assertEqual(str(department["company"]), str(self.company.id))