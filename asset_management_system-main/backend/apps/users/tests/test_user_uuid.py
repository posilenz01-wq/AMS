"""
Tests for the User model with UUID primary key.
"""

import uuid
import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


@pytest.mark.django_db
class TestUserUUID:
    """Test cases for User model with UUID primary key."""

    def test_user_creation_with_uuid(self):
        """Test that a user is created with a UUID primary key."""
        user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
        )

        # Check that the ID is a valid UUID
        assert isinstance(user.id, uuid.UUID)

        # Verify the user was created correctly
        assert user.email == "test@example.com"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False

    def test_superuser_creation_with_uuid(self):
        """Test that a superuser is created with a UUID primary key."""
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="adminpassword",
            first_name="Admin",
            last_name="User",
        )

        # Check that the ID is a valid UUID
        assert isinstance(admin.id, uuid.UUID)

        # Verify the superuser was created correctly
        assert admin.email == "admin@example.com"
        assert admin.first_name == "Admin"
        assert admin.last_name == "User"
        assert admin.is_active is True
        assert admin.is_staff is True
        assert admin.is_superuser is True

    def test_user_uuid_uniqueness(self):
        """Test that UUIDs are unique for each user."""
        users = []
        for i in range(10):
            user = User.objects.create_user(
                email=f"user{i}@example.com",
                password="password",
                first_name=f"User{i}",
                last_name="Test",
            )
            users.append(user)

        # Check that all UUIDs are unique
        uuids = [user.id for user in users]
        assert len(uuids) == len(set(uuids))

    def test_user_retrieval_by_uuid(self):
        """Test that a user can be retrieved by UUID."""
        user = User.objects.create_user(
            email="retrieve@example.com",
            password="password",
            first_name="Retrieve",
            last_name="Test",
        )

        # Retrieve the user by UUID
        retrieved_user = User.objects.get(id=user.id)
        assert retrieved_user == user
        assert retrieved_user.email == "retrieve@example.com"


@pytest.mark.django_db
class TestUserRelationships:
    """Test cases for User relationships with other models."""

    def test_user_profile_relationship(self):
        """Test that UserProfile is correctly related to User with UUID."""
        from apps.users.models import UserProfile

        user = User.objects.create_user(
            email="profile@example.com",
            password="password",
            first_name="Profile",
            last_name="Test",
        )

        profile = UserProfile.objects.create(
            user=user, bio="Test bio", address="Test address"
        )

        # Check that the profile is correctly related to the user
        assert profile.user.id == user.id
        assert user.profile == profile

    def test_notification_preference_relationship(self):
        """Test that NotificationPreference is correctly related to User with UUID."""
        from apps.users.models import NotificationPreference

        user = User.objects.create_user(
            email="notification@example.com",
            password="password",
            first_name="Notification",
            last_name="Test",
        )

        preferences = NotificationPreference.objects.create(
            user=user,
            email_notifications=True,
            push_notifications=False,
            sms_notifications=True,
        )

        # Check that the preferences are correctly related to the user
        assert preferences.user.id == user.id
        assert user.notification_preferences == preferences
