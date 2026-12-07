# Backend Scripts

This directory contains utility scripts for the Asset Management System backend.

## Available Scripts

### initialize_admin.py

A standalone script to initialize an admin user with UUID primary key.

#### Usage

```bash
python initialize_admin.py [--email EMAIL] [--first_name FIRST_NAME] [--last_name LAST_NAME] [--password PASSWORD]
```

#### Options

- `--email`: Admin email address (default: admin@example.com or from environment variable)
- `--first_name`: Admin first name (default: Admin or from environment variable)
- `--last_name`: Admin last name (default: User or from environment variable)
- `--password`: Admin password (default: adminpassword or from environment variable)

#### Environment Variables

The script uses the following environment variables if command-line arguments are not provided:

- `ADMIN_EMAIL`: Admin email address
- `ADMIN_FIRST_NAME`: Admin first name
- `ADMIN_LAST_NAME`: Admin last name
- `ADMIN_PASSWORD`: Admin password

#### Example

```bash
# Using command-line arguments
python initialize_admin.py --email admin@example.com --first_name Admin --last_name User

# Using environment variables
export ADMIN_EMAIL=admin@example.com
export ADMIN_FIRST_NAME=Admin
export ADMIN_LAST_NAME=User
export ADMIN_PASSWORD=securepassword
python initialize_admin.py
```

## Django Management Commands

For Django management commands, see the `backend/apps/users/management/commands` directory.

The equivalent Django management command for admin initialization is:

```bash
python manage.py create_admin [--email EMAIL] [--first_name FIRST_NAME] [--last_name LAST_NAME] [--password PASSWORD] [--force]
```

The `--force` option allows creating a new admin user even if one with the same email already exists.