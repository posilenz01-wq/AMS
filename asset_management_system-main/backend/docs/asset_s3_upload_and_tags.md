# Advanced Asset Creation with S3 Upload and Additional Attributes

This document describes the implementation of advanced asset creation functionality with document/image upload to S3, and additional attributes such as expense, tags, and asset condition.

## Overview

The implementation adds the following features to the Asset Management System:

1. **S3 File Upload**: Documents and images can be uploaded to AWS S3 storage
2. **Tag Management**: Assets can be tagged for flexible categorization
3. **Expense Tracking**: Additional expenses related to assets can be tracked
4. **Asset Condition Management**: Asset conditions can be tracked and reported

## Models

### Tag Model

A new `Tag` model has been added to allow flexible categorization of assets:

```python
class Tag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=50, unique=True)
    description = models.TextField(_("Description"), blank=True, null=True)
    is_active = models.BooleanField(_("Active"), default=True)
    # Timestamps and user tracking fields
```

### Asset Model Updates

The `Asset` model has been updated with the following fields:

```python
# Documents and images
documents = models.FileField(_("Documents"), upload_to="assets/documents/", blank=True, null=True)
images = models.ImageField(_("Images"), upload_to="assets/images/", blank=True, null=True)

# Expense tracking
expense = models.DecimalField(_("Expense"), max_digits=15, decimal_places=2, blank=True, null=True)

# Tags for flexible categorization
tags = models.ManyToManyField(Tag, related_name="assets", blank=True)
```

New methods have been added to the `Asset` model:

```python
def calculate_total_expense(self):
    """Calculate the total expense for this asset including purchase value and additional expenses."""
    total = 0
    if self.purchase_value:
        total += self.purchase_value
    if self.expense:
        total += self.expense
    return total

def get_condition_display(self):
    """Get a display string for the asset condition."""
    if self.asset_condition:
        return self.asset_condition.name
    return "Unknown"
```

## S3 Configuration

AWS S3 integration has been configured in `backend/asset_management/settings/s3_storage.py`:

```python
# AWS S3 Configuration
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_KEY')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME', 'asset-management-system')
AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME', 'us-east-1')
```

File validation functions have been added to ensure secure uploads:

```python
def validate_file_type(file, allowed_types):
    """Validate that the file type is allowed."""
    if file.content_type not in allowed_types:
        return False
    return True

def validate_file_size(file, max_size=MAX_UPLOAD_SIZE):
    """Validate that the file size is within limits."""
    if file.size > max_size:
        return False
    return True
```

## API Endpoints

### Tag Management

- `GET /api/assets/tags/` - List all tags
- `POST /api/assets/tags/` - Create a new tag
- `GET /api/assets/tags/{id}/` - Retrieve a specific tag
- `PUT /api/assets/tags/{id}/` - Update a tag
- `DELETE /api/assets/tags/{id}/` - Delete a tag

### Asset Creation with Tags and Files

- `POST /api/assets/` - Create a new asset with optional tags and file uploads
- `PUT /api/assets/{id}/` - Update an asset with optional tags and file uploads

### Reference Data

- `GET /api/assets/reference-data/` - Get reference data including tags for asset creation

## Usage Examples

### Creating an Asset with Tags and Files

```python
# Create an asset with tags and files
asset_data = {
    "asset_tag": "TEST-001",
    "asset_name": "Test Asset",
    "description": "Test asset description",
    "asset_category": category_id,
    "asset_status": status_id,
    "asset_condition": condition_id,
    "tag_ids": [tag1_id, tag2_id],  # Associate tags with the asset
    "expense": "500.00",  # Additional expense
}

# Add files to the request
files = {
    "documents": open("document.pdf", "rb"),
    "images": open("image.jpg", "rb"),
}

response = requests.post(
    "http://localhost:8000/api/assets/",
    data=asset_data,
    files=files,
)
```

### Filtering Assets by Tags

```python
# Get assets with a specific tag
response = requests.get(f"http://localhost:8000/api/assets/?tags={tag_id}")
```

## Deployment Instructions

1. Set up AWS S3 credentials in environment variables:
   ```
   AWS_ACCESS_KEY=your_access_key
   AWS_SECRET_KEY=your_secret_key
   AWS_STORAGE_BUCKET_NAME=your_bucket_name
   AWS_S3_REGION_NAME=your_region
   ```

2. Run migrations to update the database schema:
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```

3. Install required packages:
   ```
   pip install -r requirements.txt
   ```

## Testing

Tests have been added for the new functionality:

- `backend/apps/assets/tests/test_tag_management.py` - Tests for tag management
- `backend/apps/assets/tests/test_asset_creation.py` - Updated with tests for expense tracking

Run the tests with:
```
python manage.py test apps.assets.tests