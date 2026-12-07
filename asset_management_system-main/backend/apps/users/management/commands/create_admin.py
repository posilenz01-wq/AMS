"""
Django management command to create an admin user.

This command creates a superuser with the provided credentials or uses default values.
It checks if an admin user already exists before creating a new one.

Usage:
    python manage.py create_admin [--email EMAIL] [--first_name FIRST_NAME] [--last_name LAST_NAME] [--password PASSWORD]

Example:
    python manage.py create_admin --email admin@example.com --first_name Admin --last_name User
"""

import logging
import re
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.contrib.auth import get_user_model
from django.conf import settings

User = get_user_model()


class Command(BaseCommand):
    help = "Create an admin user with UUID primary key"

    def add_arguments(self, parser):
        parser.add_argument("--email", type=str, help="Admin email address")
        parser.add_argument("--first_name", type=str, help="Admin first name")
        parser.add_argument("--last_name", type=str, help="Admin last name")
        parser.add_argument("--password", type=str, help="Admin password")
        parser.add_argument(
            "--force", action="store_true", help="Force creation even if admin exists"
        )

    def get_admin_credentials(self, options):
        """
        Get admin credentials from options or environment variables.

        Args:
            options: Command line options

        Returns:
            dict: Admin credentials
        """
        # Default values
        credentials = {
            "email": "admin@example.com",
            "first_name": "Admin",
            "last_name": "User",
            "password": "adminpassword",  # This should be changed after first login
        }

        # Override with environment variables if available
        if hasattr(settings, "ADMIN_EMAIL"):
            credentials["email"] = settings.ADMIN_EMAIL
        if hasattr(settings, "ADMIN_FIRST_NAME"):
            credentials["first_name"] = settings.ADMIN_FIRST_NAME
        if hasattr(settings, "ADMIN_LAST_NAME"):
            credentials["last_name"] = settings.ADMIN_LAST_NAME
        if hasattr(settings, "ADMIN_PASSWORD"):
            credentials["password"] = settings.ADMIN_PASSWORD

        # Override with command line options if provided
        if options["email"]:
            credentials["email"] = options["email"]
        if options["first_name"]:
            credentials["first_name"] = options["first_name"]
        if options["last_name"]:
            credentials["last_name"] = options["last_name"]
        if options["password"]:
            credentials["password"] = options["password"]

        # Validate email format
        if not self.is_valid_email(credentials["email"]):
            raise CommandError(f"Invalid email format: {credentials['email']}")
            
        return credentials
    
    def is_valid_email(self, email):
        """
        Validate email format.
        
        Args:
            email: Email address to validate
            
        Returns:
            bool: True if email is valid, False otherwise
        """
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(email_regex, email) is not None

    def admin_exists(self, email):
        """
        Check if an admin user with the given email already exists.

        Args:
            email: Email address to check

        Returns:
            bool: True if admin exists, False otherwise
        """
        return User.objects.filter(email=email, is_superuser=True).exists()

    def create_admin_user(self, credentials):
        """
        Create a superuser with the given credentials.

        Args:
            credentials: Dict containing email, first_name, last_name, and password

        Returns:
            User: The created superuser
        """
        try:
            with transaction.atomic():
                admin_user = User.objects.create_superuser(
                    email=credentials["email"],
                    password=credentials["password"],
                    first_name=credentials["first_name"],
                    last_name=credentials["last_name"],
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Admin user created successfully: {admin_user.email}"
                    )
                )
                self.stdout.write(self.style.SUCCESS(f"UUID: {admin_user.id}"))
                return admin_user
        except ValidationError as e:
            raise CommandError(f"Validation error creating admin user: {e}")
        except Exception as e:
            raise CommandError(f"Error creating admin user: {e}")

    def handle(self, *args, **options):
        credentials = self.get_admin_credentials(options)
        force = options.get("force", False)

        if self.admin_exists(credentials["email"]):
            if not force:
                admin = User.objects.get(email=credentials["email"], is_superuser=True)
                self.stdout.write(
                    self.style.WARNING(
                        f"Admin user with email {credentials['email']} already exists."
                    )
                )
                self.stdout.write(self.style.SUCCESS(f"UUID: {admin.id}"))
                return
            else:
                # If force option is used, delete the existing admin user
                User.objects.filter(email=credentials["email"], is_superuser=True).delete()
                self.stdout.write(
                    self.style.WARNING(
                        f"Existing admin user with email {credentials['email']} deleted."
                    )
                )

        admin_user = self.create_admin_user(credentials)
        if admin_user:
            self.stdout.write(
                self.style.SUCCESS("Admin user initialization completed successfully.")
            )
        else:
            raise CommandError("Admin user initialization failed.")
