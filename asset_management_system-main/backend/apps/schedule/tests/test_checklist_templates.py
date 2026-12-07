"""
Tests for checklist template functionality.
"""
import uuid
from django.test import TransactionTestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.schedule.models import ChecklistTemplate, ChecklistTemplateItem
from apps.company.models import Company
from apps.users.models import User


class ChecklistTemplateTests(TransactionTestCase):
    """
    Test cases for checklist template functionality.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test company
        # Use a unique company name for each test
        self.company = Company.objects.create(
            name=f"Test Company {self._testMethodName}",
            description="Test Company Description"
        )

        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            company=self.company
        )

        # Set up the API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        # Create a test checklist template
        self.checklist_template = ChecklistTemplate.objects.create(
            id=uuid.uuid4(),
            name="Test Checklist Template",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )

        # Create test checklist template items
        self.checklist_item1 = ChecklistTemplateItem.objects.create(
            id=uuid.uuid4(),
            checklist_template=self.checklist_template,
            question="Test Question 1",
            display_order=0
        )

        self.checklist_item2 = ChecklistTemplateItem.objects.create(
            id=uuid.uuid4(),
            checklist_template=self.checklist_template,
            question="Test Question 2",
            display_order=1
        )

        # Define the API endpoints
        self.list_url = reverse(
            'checklist-template-list',
            kwargs={'company_id': str(self.company.id)}
        )
        self.detail_url = reverse(
            'checklist-template-detail',
            kwargs={
                'company_id': str(self.company.id),
                'pk': str(self.checklist_template.id)
            }
        )
        # Make sure there's a trailing slash on the detail URL
        if not self.detail_url.endswith('/'):
            self.detail_url = f"{self.detail_url}/"
        self.can_delete_url = f"{self.detail_url}can_delete/"
        
    def tearDown(self):
        """
        Clean up after each test.
        """
        # Delete all checklist templates
        ChecklistTemplate.objects.all().delete()
        # Delete all users
        User.objects.all().delete()
        # Delete all companies
        Company.objects.all().delete()

    def test_list_checklist_templates(self):
        """
        Test listing checklist templates.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Check if the expected template is in the response
        template_found = False
        for template in response.data:
            if template['name'] == "Test Checklist Template":
                template_found = True
                self.assertEqual(template['item_count'], 2)
                break
        self.assertTrue(template_found, "Expected template not found in response")

    def test_list_checklist_templates_with_search(self):
        """
        Test listing checklist templates with search filter.
        """
        # Create another template for testing search
        ChecklistTemplate.objects.create(
            id=uuid.uuid4(),
            name="Another Template",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Search for "Test" should return the test template
        response = self.client.get(f"{self.list_url}?search=Test")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        template_found = False
        for template in response.data:
            if template['name'] == "Test Checklist Template":
                template_found = True
                break
        self.assertTrue(template_found, "Expected template not found in response")
        
        # Search for "Template" should return both templates
        response = self.client.get(f"{self.list_url}?search=Template")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        test_template_found = False
        another_template_found = False
        for template in response.data:
            if template['name'] == "Test Checklist Template":
                test_template_found = True
            elif template['name'] == "Another Template":
                another_template_found = True
        self.assertTrue(test_template_found, "Test Checklist Template not found in response")
        self.assertTrue(another_template_found, "Another Template not found in response")

    def test_list_checklist_templates_with_sorting(self):
        """
        Test listing checklist templates with sorting.
        """
        # Create another template for testing sorting
        ChecklistTemplate.objects.create(
            id=uuid.uuid4(),
            name="Another Template",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Sort by name ascending
        response = self.client.get(f"{self.list_url}?sortBy=name&sortOrder=asc")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Find the positions of our templates in the response
        test_template_index = -1
        another_template_index = -1
        for i, template in enumerate(response.data):
            if template['name'] == "Test Checklist Template":
                test_template_index = i
            elif template['name'] == "Another Template":
                another_template_index = i
        
        # Verify both templates are found
        self.assertNotEqual(test_template_index, -1, "Test Checklist Template not found in response")
        self.assertNotEqual(another_template_index, -1, "Another Template not found in response")
        
        # Verify the order (ascending)
        self.assertLess(another_template_index, test_template_index,
                        "Templates not in ascending order by name")
        
        # Sort by name descending
        response = self.client.get(f"{self.list_url}?sortBy=name&sortOrder=desc")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Find the positions of our templates in the response
        test_template_index = -1
        another_template_index = -1
        for i, template in enumerate(response.data):
            if template['name'] == "Test Checklist Template":
                test_template_index = i
            elif template['name'] == "Another Template":
                another_template_index = i
        
        # Verify both templates are found
        self.assertNotEqual(test_template_index, -1, "Test Checklist Template not found in response")
        self.assertNotEqual(another_template_index, -1, "Another Template not found in response")
        
        # Verify the order (descending)
        self.assertLess(test_template_index, another_template_index,
                        "Templates not in descending order by name")

    def test_get_checklist_template_detail(self):
        """
        Test getting a checklist template detail.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Test Checklist Template")
        self.assertEqual(len(response.data['items']), 2)
        self.assertEqual(response.data['items'][0]['question'], "Test Question 1")
        self.assertEqual(response.data['items'][1]['question'], "Test Question 2")
        self.assertEqual(response.data['schedule_count'], 0)
        self.assertEqual(response.data['activity_count'], 0)

    def test_create_checklist_template(self):
        """
        Test creating a checklist template.
        """
        data = {
            'name': 'New Checklist Template',
            'items': [
                {
                    'question': 'New Question 1',
                    'display_order': 0
                },
                {
                    'question': 'New Question 2',
                    'display_order': 1
                }
            ]
        }

        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], "New Checklist Template")
        self.assertEqual(len(response.data['items']), 2)
        self.assertEqual(response.data['items'][0]['question'], "New Question 1")
        self.assertEqual(response.data['items'][1]['question'], "New Question 2")

        # Verify the template was created in the database
        self.assertEqual(ChecklistTemplate.objects.count(), 2)
        self.assertEqual(ChecklistTemplateItem.objects.count(), 4)

    def test_update_checklist_template(self):
        """
        Test updating a checklist template.
        """
        data = {
            'name': 'Updated Checklist Template',
            'items': [
                {
                    'question': 'Updated Question 1',
                    'display_order': 0
                },
                {
                    'question': 'Updated Question 2',
                    'display_order': 1
                },
                {
                    'question': 'New Question 3',
                    'display_order': 2
                }
            ]
        }

        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Updated Checklist Template")
        self.assertEqual(len(response.data['items']), 3)
        self.assertEqual(response.data['items'][0]['question'], "Updated Question 1")
        self.assertEqual(response.data['items'][1]['question'], "Updated Question 2")
        self.assertEqual(response.data['items'][2]['question'], "New Question 3")

        # Verify the template was updated in the database
        updated_template = ChecklistTemplate.objects.get(id=self.checklist_template.id)
        self.assertEqual(updated_template.name, "Updated Checklist Template")
        self.assertEqual(updated_template.items.count(), 3)

    def test_update_checklist_template_with_duplicate_name(self):
        """
        Test updating a checklist template with a duplicate name.
        """
        # Create another template
        other_template = ChecklistTemplate.objects.create(
            id=uuid.uuid4(),
            name="Another Template",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Try to update the test template with the name of the other template
        data = {
            'name': 'Another Template',
            'items': [
                {
                    'question': 'Updated Question 1',
                    'display_order': 0
                }
            ]
        }
        
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Check for the error in the response
        self.assertIn('errors', response.data)
        self.assertIn('non_field_errors', response.data['errors'])

    def test_delete_checklist_template(self):
        """
        Test deleting a checklist template.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['success'], True)
        self.assertEqual(response.data['message'], "Checklist template deleted successfully")

        # Verify the template was deleted from the database
        self.assertEqual(ChecklistTemplate.objects.count(), 0)
        self.assertEqual(ChecklistTemplateItem.objects.count(), 0)

    def test_can_delete_checklist_template(self):
        """
        Test checking if a checklist template can be deleted.
        """
        response = self.client.get(self.can_delete_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['canDelete'], True)
        self.assertEqual(response.data['usageCount']['schedules'], 0)

    def test_validation_errors(self):
        """
        Test validation errors when creating a checklist template.
        """
        # Test missing name
        data = {
            'items': [
                {
                    'question': 'Question 1',
                    'display_order': 0
                }
            ]
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Test missing items
        data = {
            'name': 'New Checklist Template',
            'items': []
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Test duplicate question
        data = {
            'name': 'New Checklist Template',
            'items': [
                {
                    'question': 'Duplicate Question',
                    'display_order': 0
                },
                {
                    'question': 'Duplicate Question',
                    'display_order': 1
                }
            ]
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Test duplicate name
        data = {
            'name': 'Test Checklist Template',  # Already exists
            'items': [
                {
                    'question': 'Question 1',
                    'display_order': 0
                }
            ]
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)