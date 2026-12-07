"""
Tests for the schedule API.
"""
import uuid
import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.schedule.models import Schedule
from apps.master.models import ActivityType
from apps.assets.models import Asset


@pytest.fixture
def api_client():
    """
    Fixture for an authenticated API client.
    """
    from apps.users.models import User
    
    # Create a test user
    user = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpassword'
    )
    
    # Create an API client
    client = APIClient()
    client.force_authenticate(user=user)
    
    return client, user


@pytest.fixture
def activity_type(db):
    """
    Fixture for an activity type.
    """
    from apps.company.models import Company
    
    # Create a test company
    company = Company.objects.create(name='Test Company')
    
    # Create an activity type
    activity_type = ActivityType.objects.create(
        company=company,
        name='Test Activity Type',
        description='Test Description',
        payment_required=False,
        checklist_required=False,
        file_upload_required=False
    )
    
    return activity_type


@pytest.fixture
def asset(db):
    """
    Fixture for an asset.
    """
    from apps.company.models import Company
    from apps.master.models import Location, Site
    
    # Create a test company
    company = Company.objects.create(name='Test Company')
    
    # Create a test site
    site = Site.objects.create(
        name='Test Site',
        company=company,
        address_line1='Test Address',
        city='Test City',
        zip_code='12345'
    )
    
    # Create a test location
    location = Location.objects.create(
        name='Test Location',
        site=site
    )
    
    # Create an asset
    asset = Asset.objects.create(
        asset_name='Test Asset',
        company=company,
        location=location
    )
    
    return asset


@pytest.mark.django_db
def test_create_schedule(api_client, activity_type, asset):
    """
    Test creating a schedule.
    """
    client, user = api_client
    
    # Define the URL
    url = reverse('schedule-list')
    
    # Define the data
    data = {
        'name': 'Test Schedule',
        'description': 'Test Description',
        'activity_type': activity_type.id,
        'asset': asset.id
    }
    
    # Make the request
    response = client.post(url, data, format='json')
    
    # Check the response
    assert response.status_code == status.HTTP_201_CREATED
    assert response.data['name'] == data['name']
    assert response.data['description'] == data['description']
    
    # Check the database
    schedule = Schedule.objects.get(id=response.data['id'])
    assert schedule.name == data['name']
    assert schedule.description == data['description']
    assert schedule.activity_type.id == activity_type.id
    assert schedule.asset.id == asset.id
    assert schedule.location.id == asset.location.id
    assert schedule.status == 'INACTIVE'
    assert schedule.created_by.id == user.id
    assert schedule.updated_by.id == user.id


@pytest.mark.django_db
def test_get_schedule(api_client, activity_type, asset):
    """
    Test getting a schedule.
    """
    client, user = api_client
    
    # Create a schedule
    schedule = Schedule.objects.create(
        name='Test Schedule',
        description='Test Description',
        activity_type=activity_type,
        asset=asset,
        location=asset.location,
        status='INACTIVE',
        created_by=user,
        updated_by=user
    )
    
    # Define the URL
    url = reverse('schedule-detail', args=[schedule.id])
    
    # Make the request
    response = client.get(url)
    
    # Check the response
    assert response.status_code == status.HTTP_200_OK
    assert response.data['id'] == str(schedule.id)
    assert response.data['name'] == schedule.name
    assert response.data['description'] == schedule.description
    assert response.data['activity_type']['id'] == str(activity_type.id)
    assert response.data['asset']['id'] == str(asset.id)
    assert response.data['location']['id'] == str(asset.location.id)
    assert response.data['status'] == schedule.status


@pytest.mark.django_db
def test_list_schedules(api_client, activity_type, asset):
    """
    Test listing schedules.
    """
    client, user = api_client
    
    # Create some schedules
    for i in range(3):
        Schedule.objects.create(
            name=f'Test Schedule {i}',
            description=f'Test Description {i}',
            activity_type=activity_type,
            asset=asset,
            location=asset.location,
            status='INACTIVE',
            created_by=user,
            updated_by=user
        )
    
    # Define the URL
    url = reverse('schedule-list')
    
    # Make the request
    response = client.get(url)
    
    # Check the response
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 3


@pytest.mark.django_db
def test_get_activity_types(api_client, activity_type):
    """
    Test getting activity types.
    """
    client, _ = api_client
    
    # Define the URL
    url = reverse('activity-types')
    
    # Make the request
    response = client.get(url)
    
    # Check the response
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) >= 1
    assert any(item['id'] == str(activity_type.id) for item in response.data)


@pytest.mark.django_db
def test_search_assets(api_client, asset):
    """
    Test searching assets.
    """
    client, _ = api_client
    
    # Define the URL
    url = reverse('asset-search-list')
    
    # Make the request
    response = client.get(url, {'search': asset.asset_name})
    
    # Check the response
    assert response.status_code == status.HTTP_200_OK
    assert response.data['total'] >= 1
    assert any(item['id'] == str(asset.id) for item in response.data['results'])