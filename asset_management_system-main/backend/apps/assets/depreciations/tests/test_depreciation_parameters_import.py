"""
Tests for the depreciation parameters import functionality.
"""
import pytest
import io
import csv
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationParametersHistory
from decimal import Decimal
from datetime import date


@pytest.mark.django_db
class TestDepreciationParametersImport:
    """
    Test class for depreciation parameters import functionality.
    """

    def test_get_template(self, authenticated_client, company):
        """
        Test downloading the template CSV file.
        """
        url = reverse('asset-depreciation-parameters-import-template')
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
        assert 'attachment; filename=' in response['Content-Disposition']

        # Check CSV content
        content = response.content.decode('utf-8')
        reader = csv.reader(io.StringIO(content))
        headers = next(reader)
        example_row = next(reader)

        expected_headers = [
            'asset_tag',
            'depreciation_rate',
            'depreciation_start_date',
            'expected_end_date',
            'residual_value',
            'accumulated_depreciation_opening_balance',
            'change_reason'
        ]

        assert headers == expected_headers
        assert len(example_row) == len(expected_headers)

    def test_preview_import_valid_data(self, authenticated_client, company, asset_factory):
        """
        Test previewing import with valid data.
        """
        # Create test assets
        asset1 = asset_factory(company=company, asset_tag='ASSET-001')
        asset2 = asset_factory(company=company, asset_tag='ASSET-002')

        # Create CSV file
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        writer.writerow([
            'asset_tag',
            'depreciation_rate',
            'depreciation_start_date',
            'expected_end_date',
            'residual_value',
            'accumulated_depreciation_opening_balance',
            'change_reason'
        ])
        writer.writerow([
            'ASSET-001',
            '10.00',
            '2025-01-01',
            '2030-01-01',
            '1000.00',
            '0.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-002',
            '15.00',
            '2025-02-01',
            '2029-02-01',
            '500.00',
            '100.00',
            'Initial setup'
        ])

        csv_file.seek(0)
        csv_file_content = csv_file.getvalue().encode('utf-8')

        url = reverse('asset-depreciation-parameters-import-preview')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(csv_file_content)},
            format='multipart'
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['totalRows'] == 2
        assert response.data['data']['validRows'] == 2
        assert response.data['data']['errorRows'] == 0
        assert len(response.data['data']['previewResults']) == 2

        # Check preview results for first asset
        preview1 = next(r for r in response.data['data']['previewResults'] if r['assetTag'] == 'ASSET-001')
        assert preview1['assetName'] == asset1.asset_name
        assert preview1['newParameters']['depreciation_rate'] == '10.00'
        assert preview1['newParameters']['depreciation_start_date'] == '2025-01-01'
        assert preview1['newParameters']['expected_end_date'] == '2030-01-01'
        assert preview1['newParameters']['residual_value'] == '1000.00'
        assert preview1['newParameters']['accumulated_depreciation_opening_balance'] == '0.00'
        assert preview1['changeReason'] == 'Initial setup'

        # Check preview results for second asset
        preview2 = next(r for r in response.data['data']['previewResults'] if r['assetTag'] == 'ASSET-002')
        assert preview2['assetName'] == asset2.asset_name
        assert preview2['newParameters']['depreciation_rate'] == '15.00'
        assert preview2['newParameters']['depreciation_start_date'] == '2025-02-01'
        assert preview2['newParameters']['expected_end_date'] == '2029-02-01'
        assert preview2['newParameters']['residual_value'] == '500.00'
        assert preview2['newParameters']['accumulated_depreciation_opening_balance'] == '100.00'
        assert preview2['changeReason'] == 'Initial setup'

    def test_preview_import_invalid_data(self, authenticated_client, company, asset_factory):
        """
        Test previewing import with invalid data.
        """
        # Create test asset
        asset = asset_factory(company=company, asset_tag='ASSET-001', purchase_value=Decimal('5000.00'))

        # Create CSV file with invalid data
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        writer.writerow([
            'asset_tag',
            'depreciation_rate',
            'depreciation_start_date',
            'expected_end_date',
            'residual_value',
            'accumulated_depreciation_opening_balance',
            'change_reason'
        ])
        writer.writerow([
            'ASSET-001',
            '101.00',  # Invalid: > 100%
            '2025-01-01',
            '2030-01-01',
            '1000.00',
            '0.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-999',  # Invalid: non-existent asset
            '15.00',
            '2025-02-01',
            '2029-02-01',
            '500.00',
            '100.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-001',
            '10.00',
            '2025-01-01',
            '2024-01-01',  # Invalid: end date before start date
            '1000.00',
            '0.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-001',
            '10.00',
            '2025-01-01',
            '2030-01-01',
            '6000.00',  # Invalid: residual value > purchase value
            '0.00',
            'Initial setup'
        ])

        csv_file.seek(0)
        csv_file_content = csv_file.getvalue().encode('utf-8')

        url = reverse('asset-depreciation-parameters-import-preview')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(csv_file_content)},
            format='multipart'
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['totalRows'] == 4
        assert response.data['data']['validRows'] == 0
        assert response.data['data']['errorRows'] == 4
        assert len(response.data['data']['errors']) == 4

        # Check error messages
        errors = response.data['data']['errors']
        assert any('depreciation_rate' in str(e['errors']) for e in errors)
        assert any('Asset with this tag does not exist' in str(e['error']) for e in errors)
        assert any('expected_end_date' in str(e['errors']) for e in errors)
        assert any('residual_value' in str(e['errors']) for e in errors)

    def test_import_parameters(self, authenticated_client, company, asset_factory):
        """
        Test importing depreciation parameters.
        """
        # Create test assets
        asset1 = asset_factory(company=company, asset_tag='ASSET-001')
        asset2 = asset_factory(company=company, asset_tag='ASSET-002')

        # Create CSV file
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        writer.writerow([
            'asset_tag',
            'depreciation_rate',
            'depreciation_start_date',
            'expected_end_date',
            'residual_value',
            'accumulated_depreciation_opening_balance',
            'change_reason'
        ])
        writer.writerow([
            'ASSET-001',
            '10.00',
            '2025-01-01',
            '2030-01-01',
            '1000.00',
            '0.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-002',
            '15.00',
            '2025-02-01',
            '2029-02-01',
            '500.00',
            '100.00',
            'Initial setup'
        ])

        csv_file.seek(0)
        csv_file_content = csv_file.getvalue().encode('utf-8')

        # Get initial history count
        initial_history_count = DepreciationParametersHistory.objects.count()

        url = reverse('asset-depreciation-parameters-import')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(csv_file_content)},
            format='multipart'
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['totalRows'] == 2
        assert response.data['data']['updatedCount'] == 2
        assert response.data['data']['failedCount'] == 0

        # Check that assets were updated
        asset1.refresh_from_db()
        asset2.refresh_from_db()

        assert asset1.depreciation_rate == Decimal('10.00')
        assert asset1.depreciation_start_date == date(2025, 1, 1)
        assert asset1.expected_end_date == date(2030, 1, 1)
        assert asset1.residual_value == Decimal('1000.00')
        assert asset1.accumulated_depreciation_opening_balance == Decimal('0.00')

        assert asset2.depreciation_rate == Decimal('15.00')
        assert asset2.depreciation_start_date == date(2025, 2, 1)
        assert asset2.expected_end_date == date(2029, 2, 1)
        assert asset2.residual_value == Decimal('500.00')
        assert asset2.accumulated_depreciation_opening_balance == Decimal('100.00')

        # Check that history records were created
        assert DepreciationParametersHistory.objects.count() == initial_history_count + 2

    def test_import_parameters_mixed_valid_invalid(self, authenticated_client, company, asset_factory):
        """
        Test importing depreciation parameters with a mix of valid and invalid data.
        """
        # Create test assets
        asset1 = asset_factory(company=company, asset_tag='ASSET-001')
        asset2 = asset_factory(company=company, asset_tag='ASSET-002', purchase_value=Decimal('5000.00'))

        # Create CSV file with mixed valid and invalid data
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        writer.writerow([
            'asset_tag',
            'depreciation_rate',
            'depreciation_start_date',
            'expected_end_date',
            'residual_value',
            'accumulated_depreciation_opening_balance',
            'change_reason'
        ])
        writer.writerow([
            'ASSET-001',
            '10.00',
            '2025-01-01',
            '2030-01-01',
            '1000.00',
            '0.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-002',
            '15.00',
            '2025-02-01',
            '2029-02-01',
            '6000.00',  # Invalid: residual value > purchase value
            '100.00',
            'Initial setup'
        ])
        writer.writerow([
            'ASSET-999',  # Invalid: non-existent asset
            '15.00',
            '2025-02-01',
            '2029-02-01',
            '500.00',
            '100.00',
            'Initial setup'
        ])

        csv_file.seek(0)
        csv_file_content = csv_file.getvalue().encode('utf-8')

        # Get initial history count
        initial_history_count = DepreciationParametersHistory.objects.count()

        url = reverse('asset-depreciation-parameters-import')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(csv_file_content)},
            format='multipart'
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['totalRows'] == 3
        assert response.data['data']['updatedCount'] == 1
        assert response.data['data']['failedCount'] == 2
        assert len(response.data['data']['failedRows']) == 2

        # Check that valid asset was updated
        asset1.refresh_from_db()
        assert asset1.depreciation_rate == Decimal('10.00')
        assert asset1.depreciation_start_date == date(2025, 1, 1)
        assert asset1.expected_end_date == date(2030, 1, 1)
        assert asset1.residual_value == Decimal('1000.00')
        assert asset1.accumulated_depreciation_opening_balance == Decimal('0.00')

        # Check that invalid asset was not updated
        asset2.refresh_from_db()
        assert asset2.residual_value != Decimal('6000.00')

        # Check that history record was created only for valid asset
        assert DepreciationParametersHistory.objects.count() == initial_history_count + 1

    def test_import_parameters_invalid_file(self, authenticated_client, company):
        """
        Test importing with invalid file format.
        """
        # Test with non-CSV file
        url = reverse('asset-depreciation-parameters-import')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(b'Not a CSV file')},
            format='multipart'
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'CSV file has no headers' in response.data['message']

        # Test with missing required headers
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        writer.writerow(['depreciation_rate', 'expected_end_date'])  # Missing asset_tag
        writer.writerow(['10.00', '2030-01-01'])

        csv_file.seek(0)
        csv_file_content = csv_file.getvalue().encode('utf-8')

        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(csv_file_content)},
            format='multipart'
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'missing required headers' in response.data['message']

    def test_import_parameters_no_file(self, authenticated_client, company):
        """
        Test importing without providing a file.
        """
        url = reverse('asset-depreciation-parameters-import')
        response = authenticated_client.post(url, {}, format='multipart')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'No file provided' in response.data['message']

    def test_import_parameters_wrong_extension(self, authenticated_client, company):
        """
        Test importing with wrong file extension.
        """
        url = reverse('asset-depreciation-parameters-import')
        response = authenticated_client.post(
            url,
            {'file': io.BytesIO(b'Not a CSV file')},
            {'Content-Disposition': 'attachment; filename="test.txt"'},
            format='multipart'
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False