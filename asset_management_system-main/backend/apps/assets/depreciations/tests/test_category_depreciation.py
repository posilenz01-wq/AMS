"""
Tests for category-based depreciation functionality.
"""
import pytest
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.assets.models import Asset
from apps.assets.categories.models import AssetCategory
from apps.company.models import Company
from apps.master.models import AssetStatus, AssetCondition
from apps.assets.depreciations.services.category_depreciation_service import CategoryDepreciationService

User = get_user_model()


class CategoryDepreciationServiceTestCase(TestCase):
    """
    Test cases for category-based depreciation service.
    """

    def setUp(self):
        """Set up test data."""
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        # Create test company
        self.company = Company.objects.create(
            name='Test Company',
            created_by=self.user
        )
        self.user.company = self.company
        self.user.save()

        # Create asset status and condition
        self.asset_status = AssetStatus.objects.create(name='Active')
        self.asset_condition = AssetCondition.objects.create(name='Good')

        # Create asset category with default depreciation parameters
        self.category = AssetCategory.objects.create(
            name='Test Category',
            company=self.company,
            default_depreciation_rate=Decimal('10.00'),
            default_useful_life_years=10,
            default_residual_value_percentage=Decimal('5.00'),
            created_by=self.user
        )

        # Create asset without depreciation parameters
        self.asset_no_params = Asset.objects.create(
            asset_name='Test Asset No Params',
            asset_tag='TA-001',
            company=self.company,
            asset_category=self.category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            purchase_value=Decimal('10000.00'),
            purchase_date=date.today(),
            created_by=self.user
        )

        # Create asset with custom depreciation parameters
        self.asset_custom_params = Asset.objects.create(
            asset_name='Test Asset Custom Params',
            asset_tag='TA-002',
            company=self.company,
            asset_category=self.category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            purchase_value=Decimal('15000.00'),
            purchase_date=date.today(),
            depreciation_rate=Decimal('15.00'),
            residual_value=Decimal('1500.00'),
            created_by=self.user
        )

    def test_get_effective_depreciation_rate_asset_precedence(self):
        """Test that asset-level depreciation rate takes precedence over category default."""
        # Asset with custom rate should use asset rate
        effective_rate = CategoryDepreciationService.get_effective_depreciation_rate(self.asset_custom_params)
        self.assertEqual(effective_rate, Decimal('15.00'))

        # Asset without rate should use category default
        effective_rate = CategoryDepreciationService.get_effective_depreciation_rate(self.asset_no_params)
        self.assertEqual(effective_rate, Decimal('10.00'))

    def test_get_effective_residual_value_asset_precedence(self):
        """Test that asset-level residual value takes precedence over category default."""
        # Asset with custom residual value should use asset value
        effective_residual = CategoryDepreciationService.get_effective_residual_value(self.asset_custom_params)
        self.assertEqual(effective_residual, Decimal('1500.00'))

        # Asset without residual value should use category default percentage
        effective_residual = CategoryDepreciationService.get_effective_residual_value(self.asset_no_params)
        expected_residual = self.asset_no_params.purchase_value * (Decimal('5.00') / Decimal('100.00'))
        self.assertEqual(effective_residual, expected_residual)

    def test_apply_category_defaults_to_asset(self):
        """Test applying category defaults to an asset."""
        # Apply defaults to asset without parameters
        result = CategoryDepreciationService.apply_category_defaults_to_asset(self.asset_no_params)
        
        self.assertTrue(result["applied"])
        self.assertEqual(result["category_name"], "Test Category")
        self.assertIn("depreciation_rate", result["parameters"])
        self.assertIn("residual_value", result["parameters"])

        # Refresh asset from database
        self.asset_no_params.refresh_from_db()
        self.assertEqual(self.asset_no_params.depreciation_rate, Decimal('10.00'))

    def test_apply_category_defaults_with_override(self):
        """Test applying category defaults with override existing parameters."""
        original_rate = self.asset_custom_params.depreciation_rate
        
        # Apply defaults without override (should not change)
        result = CategoryDepreciationService.apply_category_defaults_to_asset(
            self.asset_custom_params, override_existing=False
        )
        self.asset_custom_params.refresh_from_db()
        self.assertEqual(self.asset_custom_params.depreciation_rate, original_rate)

        # Apply defaults with override (should change)
        result = CategoryDepreciationService.apply_category_defaults_to_asset(
            self.asset_custom_params, override_existing=True
        )
        self.asset_custom_params.refresh_from_db()
        self.assertEqual(self.asset_custom_params.depreciation_rate, Decimal('10.00'))

    def test_bulk_apply_category_defaults(self):
        """Test bulk application of category defaults."""
        asset_ids = [str(self.asset_no_params.id), str(self.asset_custom_params.id)]
        
        result = CategoryDepreciationService.bulk_apply_category_defaults(
            asset_ids, override_existing=False
        )
        
        self.assertEqual(result["total_assets"], 2)
        self.assertEqual(result["updated_assets"], 1)  # Only asset_no_params should be updated
        self.assertEqual(result["skipped_assets"], 1)  # asset_custom_params should be skipped

    def test_get_category_depreciation_summary(self):
        """Test getting category depreciation summary."""
        summary = CategoryDepreciationService.get_category_depreciation_summary(self.category.id)
        
        self.assertEqual(summary["category"]["name"], "Test Category")
        self.assertEqual(summary["category"]["default_depreciation_rate"], Decimal('10.00'))
        self.assertEqual(summary["assets_summary"]["total_assets"], 2)

    def test_preview_category_defaults_application(self):
        """Test previewing category defaults application."""
        preview = CategoryDepreciationService.preview_category_defaults_application(self.category.id)
        
        self.assertEqual(preview["category"]["name"], "Test Category")
        self.assertEqual(len(preview["preview"]), 2)
        self.assertEqual(preview["summary"]["total_assets"], 2)
        
        # Check that one asset will be updated and one won't
        assets_to_update = [p for p in preview["preview"] if p["will_be_updated"]]
        self.assertEqual(len(assets_to_update), 1)

    def test_asset_without_category(self):
        """Test behavior with asset that has no category."""
        # Create asset without category
        asset_no_category = Asset.objects.create(
            asset_name='Test Asset No Category',
            asset_tag='TA-003',
            company=self.company,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            purchase_value=Decimal('5000.00'),
            purchase_date=date.today(),
            created_by=self.user
        )

        # Should return default values
        effective_rate = CategoryDepreciationService.get_effective_depreciation_rate(asset_no_category)
        self.assertEqual(effective_rate, Decimal('0.00'))

        effective_residual = CategoryDepreciationService.get_effective_residual_value(asset_no_category)
        self.assertEqual(effective_residual, Decimal('0.00'))

    def test_category_without_defaults(self):
        """Test behavior with category that has no default parameters."""
        # Create category without defaults
        category_no_defaults = AssetCategory.objects.create(
            name='Category No Defaults',
            company=self.company,
            created_by=self.user
        )

        # Create asset in this category
        asset_no_defaults = Asset.objects.create(
            asset_name='Test Asset No Defaults',
            asset_tag='TA-004',
            company=self.company,
            asset_category=category_no_defaults,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            purchase_value=Decimal('8000.00'),
            purchase_date=date.today(),
            created_by=self.user
        )

        # Should return default values
        effective_rate = CategoryDepreciationService.get_effective_depreciation_rate(asset_no_defaults)
        self.assertEqual(effective_rate, Decimal('0.00'))

        effective_residual = CategoryDepreciationService.get_effective_residual_value(asset_no_defaults)
        self.assertEqual(effective_residual, Decimal('0.00'))