#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
import dotenv


def main():
    """Run administrative tasks."""
    # Load environment variables from .env file
    dotenv.load_dotenv()

    # Set the default Django settings module
    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE", "settings.development"
    )

    # List of blocked commands
    BLOCKED_COMMANDS = ['migrate', 'showmigrations', 'makemigrations']

    # Check if a blocked command is being executed
    if len(sys.argv) > 1 and sys.argv[1] in BLOCKED_COMMANDS:
        print(f"Error: The '{sys.argv[1]}' command is disabled. Please use `ams_{sys.argv[1]}` command which is customized to handle AMS requirements.")
        sys.exit(1)

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
