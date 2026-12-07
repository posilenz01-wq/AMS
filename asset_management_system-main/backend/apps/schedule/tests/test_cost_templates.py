"""
Tests for cost template functionality.
"""
import uuid
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from apps.schedule.models import CostTemplate, CostTemplateItem
from apps.company.models import Company
from apps.users.models import User


class CostTemplateModelTests(TestCase):
    """
    Tests for the CostTemplate model.
    """
    def setUp(self):
        """
        Set up test data.
        """
        self.company = Company.objects.create(
            name="Test Company"
        )
        self.user = User.objects.create(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            company=self.company
        )

    def test_create_cost_template(self):
        """
        Test creating a cost template.
        """
        cost_template = CostTemplate.objects.create(
            company=self.company,
            name="Test Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        self.assertEqual(cost_template.name, "Test Cost Template")
        self.assertEqual(cost_template.company, self.company)
        self.assertEqual(cost_template.created_by, self.user)
        self.assertEqual(cost_template.updated_by, self.user)

    def test_create_cost_template_item(self):
        """
        Test creating a cost template item.
        """
        cost_template = CostTemplate.objects.create(
            company=self.company,
            name="Test Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        item = CostTemplateItem.objects.create(
            cost_template=cost_template,
            label="Test Label",
            is_mandatory=True,
            display_order=0
        )
        self.assertEqual(item.label, "Test Label")
        self.assertEqual(item.is_mandatory, True)
        self.assertEqual(item.display_order, 0)
        self.assertEqual(item.cost_template, cost_template)

    def test_cost_template_unique_constraint(self):
        """
        Test that cost templates must have unique names within a company.
        """
        CostTemplate.objects.create(
            company=self.company,
            name="Test Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        
        # Creating another template with the same name should raise an error
        with self.assertRaises(Exception):
            CostTemplate.objects.create(
                company=self.company,
                name="Test Cost Template",
                created_by=self.user,
                updated_by=self.user
            )
        
        # Creating a template with the same name in a different company should work
        other_company = Company.objects.create(
            name="Other Company"
        )
        template = CostTemplate.objects.create(
            company=other_company,
            name="Test Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        self.assertEqual(template.name, "Test Cost Template")
        self.assertEqual(template.company, other_company)

    def test_cost_template_item_unique_constraint(self):
        """
        Test that cost template items must have unique labels within a template.
        """
        cost_template = CostTemplate.objects.create(
            company=self.company,
            name="Test Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=cost_template,
            label="Test Label",
            is_mandatory=True,
            display_order=0
        )
        
        # Creating another item with the same label should raise an error
        with self.assertRaises(Exception):
            CostTemplateItem.objects.create(
                cost_template=cost_template,
                label="Test Label",
                is_mandatory=False,
                display_order=1
            )
        
        # Creating an item with the same label in a different template should work
        other_template = CostTemplate.objects.create(
            company=self.company,
            name="Other Cost Template",
            created_by=self.user,
            updated_by=self.user
        )
        item = CostTemplateItem.objects.create(
            cost_template=other_template,
            label="Test Label",
            is_mandatory=False,
            display_order=0
        )
        self.assertEqual(item.label, "Test Label")
        self.assertEqual(item.cost_template, other_template)


class CostTemplateAPITests(TestCase):
    """
    Tests for the cost template API endpoints.
    """
    def setUp(self):
        """
        Set up test data.
        """
        self.client = APIClient()
        self.company = Company.objects.create(
            name="Test Company"
        )
        self.user = User.objects.create(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            company=self.company
        )
        self.client.force_authenticate(user=self.user)
        
        self.cost_template_url = reverse(
            'cost-template-list',
            kwargs={'company_id': self.company.id}
        )

    def test_create_cost_template(self):
        """
        Test creating a cost template via the API.
        """
        data = {
            'name': 'API Test Template',
            'items': [
                {
                    'label': 'Item 1',
                    'is_mandatory': True,
                    'display_order': 0
                },
                {
                    'label': 'Item 2',
                    'is_mandatory': False,
                    'display_order': 1
                }
            ]
        }
        response = self.client.post(self.cost_template_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'API Test Template')
        self.assertEqual(len(response.data['items']), 2)
        
        # Check that the template was created in the database
        self.assertTrue(
            CostTemplate.objects.filter(
                company=self.company,
                name='API Test Template'
            ).exists()
        )
        
        # Check that the items were created in the database
        template = CostTemplate.objects.get(
            company=self.company,
            name='API Test Template'
        )
        self.assertEqual(template.items.count(), 2)
        self.assertTrue(
            template.items.filter(label='Item 1', is_mandatory=True).exists()
        )
        self.assertTrue(
            template.items.filter(label='Item 2', is_mandatory=False).exists()
        )

    def test_get_cost_template_list(self):
        """
        Test getting a list of cost templates via the API.
        """
        # Create some test templates
        template1 = CostTemplate.objects.create(
            company=self.company,
            name="Template 1",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=template1,
            label="Item 1",
            is_mandatory=True,
            display_order=0
        )
        
        template2 = CostTemplate.objects.create(
            company=self.company,
            name="Template 2",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=template2,
            label="Item 2",
            is_mandatory=False,
            display_order=0
        )
        
        # Get the list of templates
        response = self.client.get(self.cost_template_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
        # Check that the templates are in the response
        template_names = [template['name'] for template in response.data]
        self.assertIn('Template 1', template_names)
        self.assertIn('Template 2', template_names)

    def test_get_cost_template_detail(self):
        """
        Test getting a cost template detail via the API.
        """
        # Create a test template
        template = CostTemplate.objects.create(
            company=self.company,
            name="Detail Test Template",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=template,
            label="Item 1",
            is_mandatory=True,
            display_order=0
        )
        CostTemplateItem.objects.create(
            cost_template=template,
            label="Item 2",
            is_mandatory=False,
            display_order=1
        )
        
        # Get the template detail
        url = reverse(
            'cost-template-detail',
            kwargs={'company_id': self.company.id, 'pk': template.id}
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Detail Test Template')
        self.assertEqual(len(response.data['items']), 2)
        
        # Check that the items are in the response
        item_labels = [item['label'] for item in response.data['items']]
        self.assertIn('Item 1', item_labels)
        self.assertIn('Item 2', item_labels)

    def test_update_cost_template(self):
        """
        Test updating a cost template via the API.
        """
        # Create a test template
        template = CostTemplate.objects.create(
            company=self.company,
            name="Update Test Template",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=template,
            label="Item 1",
            is_mandatory=True,
            display_order=0
        )
        
        # Update the template
        url = reverse(
            'cost-template-detail',
            kwargs={'company_id': self.company.id, 'pk': template.id}
        )
        data = {
            'name': 'Updated Template',
            'items': [
                {
                    'label': 'Updated Item 1',
                    'is_mandatory': False,
                    'display_order': 0
                },
                {
                    'label': 'New Item',
                    'is_mandatory': True,
                    'display_order': 1
                }
            ]
        }
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Template')
        self.assertEqual(len(response.data['items']), 2)
        
        # Check that the template was updated in the database
        template.refresh_from_db()
        self.assertEqual(template.name, 'Updated Template')
        self.assertEqual(template.items.count(), 2)
        self.assertTrue(
            template.items.filter(label='Updated Item 1', is_mandatory=False).exists()
        )
        self.assertTrue(
            template.items.filter(label='New Item', is_mandatory=True).exists()
        )

    def test_delete_cost_template(self):
        """
        Test deleting a cost template via the API.
        """
        # Create a test template
        template = CostTemplate.objects.create(
            company=self.company,
            name="Delete Test Template",
            created_by=self.user,
            updated_by=self.user
        )
        CostTemplateItem.objects.create(
            cost_template=template,
            label="Item 1",
            is_mandatory=True,
            display_order=0
        )
        
        # Delete the template
        url = reverse(
            'cost-template-detail',
            kwargs={'company_id': self.company.id, 'pk': template.id}
        )
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check that the template was deleted from the database
        self.assertFalse(
            CostTemplate.objects.filter(id=template.id).exists()
        )
        
        # Check that the items were deleted from the database
        self.assertEqual(
            CostTemplateItem.objects.filter(cost_template_id=template.id).count(),
            0
        )

    def test_validation_errors(self):
        """
        Test validation errors when creating a cost template.
        """
        # Test missing name
        data = {
            'items': [
                {
                    'label': 'Item 1',
                    'is_mandatory': True,
                    'display_order': 0
                }
            ]
        }
        response = self.client.post(self.cost_template_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)
        
        # Test missing items
        data = {
            'name': 'Test Template'
        }
        response = self.client.post(self.cost_template_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('items', response.data)
        
        # Test empty items list
        data = {
            'name': 'Test Template',
            'items': []
        }
        response = self.client.post(self.cost_template_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('items', response.data)
        
        # Test duplicate item labels
        data = {
            'name': 'Test Template',
            'items': [
                {
                    'label': 'Duplicate',
                    'is_mandatory': True,
                    'display_order': 0
                },
                {
                    'label': 'Duplicate',
                    'is_mandatory': False,
                    'display_order': 1
                }
            ]
        }
        response = self.client.post(self.cost_template_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('items', response.data)