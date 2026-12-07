"""
Tests for the create_admin management command.
"""

import pytest
from io import StringIO
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.core.management.base import CommandError

User = get_user_model()


@pytest.mark.django_db
class TestCreateAdminCommand:
    """Test cases for the create_admin management command."""

    def test_command_creates_admin(self):
        """Test that the command creates an admin user."""
        out = StringIO()
        call_command(
            "create_admin",
            email="testadmin@example.com",
            first_name="Test",
            last_name="Admin",
            password="testpassword",
            stdout=out,
        )

        # Check that the admin was created
        admin = User.objects.get(email="testadmin@example.com")
        assert admin.is_superuser is True
        assert admin.is_staff is True
        assert admin.first_name == "Test"
        assert admin.last_name == "Admin"

        # Check the output
        output = out.getvalue()
        assert "Admin user created successfully" in output
        assert "UUID:" in output

    def test_command_with_existing_admin(self):
        """Test that the command handles existing admin users."""
        # Create an admin user first
        User.objects.create_superuser(
            email="existingadmin@example.com",
            password="adminpassword",
            first_name="Existing",
            last_name="Admin",
        )

        out = StringIO()
        call_command("create_admin", email="existingadmin@example.com", stdout=out)

        # Check the output
        output = out.getvalue()
        assert "already exists" in output
        assert "UUID:" in output

    def test_command_with_force_option(self):
        """Test that the force option creates a new admin even if one exists."""
        # Create an admin user first
        User.objects.create_superuser(
            email="forceadmin@example.com",
            password="adminpassword",
            first_name="Force",
            last_name="Admin",
        )

        # Count admins before
        admin_count_before = User.objects.filter(is_superuser=True).count()

        out = StringIO()
        call_command(
            "create_admin",
            email="forceadmin@example.com",
            first_name="New",
            last_name="Admin",
            password="newpassword",
            force=True,
            stdout=out,
        )

        # Check that the admin was replaced (count should remain the same)
        admin_count_after = User.objects.filter(is_superuser=True).count()
        assert admin_count_after == admin_count_before
        
        # Check that the admin has the new details
        admin = User.objects.get(email="forceadmin@example.com")
        assert admin.first_name == "New"
        assert admin.last_name == "Admin"

        # Check the output
        output = out.getvalue()
        assert "Admin user created successfully" in output
        assert "UUID:" in output

    def test_command_with_default_values(self):
        """Test that the command uses default values when not provided."""
        out = StringIO()
        call_command("create_admin", stdout=out)

        # Check that the admin was created with default values
        admin = User.objects.get(email="admin@example.com")
        assert admin.is_superuser is True
        assert admin.is_staff is True
        assert admin.first_name == "Admin"
        assert admin.last_name == "User"

        # Check the output
        output = out.getvalue()
        assert "Admin user created successfully" in output
        assert "UUID:" in output

    def test_command_with_invalid_email(self):
        """Test that the command raises an error with invalid email."""
        out = StringIO()
        err = StringIO()

        with pytest.raises(CommandError):
            call_command("create_admin", email="invalid-email", stdout=out, stderr=err)
