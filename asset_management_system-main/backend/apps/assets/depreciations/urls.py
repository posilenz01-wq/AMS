"""
URL patterns for the depreciation module.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.assets.depreciations.views import DepreciationReportViewSet
from apps.assets.depreciations.views_parameters import (
    AssetDepreciationParametersView,
    BulkDepreciationParametersView,
    BulkDepreciationParametersPreviewView,
    DepreciationParametersHistoryView,
    DepreciationParametersHistoryExportView,
)
from apps.assets.depreciations.views_calculations import (
    DepreciationCalculationViewSet,
    AssetDepreciationView,
    AssetDailyDepreciationRateView,
    AssetNBVView,
    NBVHistoryView,
    NBVHistoryExportView,
    NBVProjectionView,
    NBVComparisonView,
    DepreciationRecalculationView,
    AllAssetsNBVPandasView
)
from apps.assets.depreciations.views_category import (
    CategoryDepreciationParametersView,
    category_depreciation_summary,
    apply_category_defaults_to_assets,
    preview_category_defaults_application,
    asset_effective_depreciation_parameters
)
from apps.assets.depreciations.views_disposal import (
    DisposalAccumulatedDepreciationView,
    DisposalGainLossView,
    DisposalFinancialEntriesView,
    DisposalFinancialEntriesPreviewView,
    PartialDisposalView,
    DisposalFinancialHistoryView,
    # DisposedAssetsListView
)
from apps.assets.depreciations.views import AssetDepreciationListView

# Create routers
router = DefaultRouter()
router.register(r'reports', DepreciationReportViewSet, basename='depreciation-reports')
router.register(r'calculations', DepreciationCalculationViewSet, basename='depreciation-calculations')

urlpatterns = [
    # Router URLs
    path('', include(router.urls)),
    
    # Asset Depreciation Parameters Management (US-DEP-APM-01, 02, 03, 04)
    path('assets/<uuid:pk>/depreciation-parameters/', AssetDepreciationParametersView.as_view(), name='asset-depreciation-parameters'),
    path('assets/bulk/depreciation-parameters/', BulkDepreciationParametersView.as_view(), name='asset-depreciation-parameters-bulk'),
    path('assets/bulk/depreciation-parameters/preview/', BulkDepreciationParametersPreviewView.as_view(), name='asset-depreciation-parameters-bulk-preview'),
    path('parameters/history/', DepreciationParametersHistoryView.as_view(), name='depreciation-parameters-history-list'),
    path('parameters/history/export/', DepreciationParametersHistoryExportView.as_view(), name='depreciation-parameters-history-export-history'),
    
    # Depreciation Calculation Engine (US-DEP-DCE-01, 02, 03, 04, 05)
    path('assets/<uuid:asset_id>/depreciation/as-of-date/', AssetDepreciationView.as_view(), name='asset-depreciation-for-date'),
    path('assets/<uuid:asset_id>/depreciation/daily-rate/', AssetDailyDepreciationRateView.as_view(), name='asset-daily-depreciation-rate'),
    path('assets/<uuid:asset_id>/depreciation/recalculate/preview/', DepreciationRecalculationView.as_view(), name='depreciation-parameters-recalculation-preview'),
    
    # Net Book Value Calculation (US-DEP-NBV-01, 02, 03, 04, 05)
    path('assets/<uuid:asset_id>/nbv/', AssetNBVView.as_view(), name='asset-nbv'),
    path('assets/nbv/all/', AllAssetsNBVPandasView.as_view(), name='all-assets-nbv-pandas'),
    path('nbv/history/', NBVHistoryView.as_view(), name='nbv-history-list'),
    path('nbv/history/export/', NBVHistoryExportView.as_view(), name='nbv-history-export'),
    path('nbv/projection/', NBVProjectionView.as_view(), name='asset-nbv-projection'),
    path('nbv/comparison/', NBVComparisonView.as_view(), name='asset-nbv-comparison'),
    
    # Compact listing for depreciation UI
    path('assets/depreciation-list/', AssetDepreciationListView.as_view(), name='asset-depreciation-list'),
    
    # Disposal Integration (US-DEP-DI-01, 02, 03, 04, 05)
    path('assets/<uuid:asset_id>/disposal/accumulated-depreciation/', DisposalAccumulatedDepreciationView.as_view(), name='disposal-accumulated-depreciation'),
    path('assets/<uuid:asset_id>/disposal/gain-loss/', DisposalGainLossView.as_view(), name='disposal-gain-loss'),
    path('assets/<uuid:asset_id>/disposal/financial-entries/', DisposalFinancialEntriesView.as_view(), name='disposal-financial-entries'),
    path('assets/<uuid:asset_id>/disposal/financial-entries/preview/', DisposalFinancialEntriesPreviewView.as_view(), name='disposal-financial-entries-preview'),
    path('assets/<uuid:asset_id>/disposal/partial/', PartialDisposalView.as_view(), name='disposal-partial'),
    path('assets/<uuid:asset_id>/disposal/history/', DisposalFinancialHistoryView.as_view(), name='disposal-financial-history'),
    
    # Category-based Depreciation Management
    path('categories/<uuid:pk>/depreciation-parameters/', CategoryDepreciationParametersView.as_view(), name='category-depreciation-parameters'),
    path('categories/<uuid:category_id>/depreciation-summary/', category_depreciation_summary, name='category-depreciation-summary'),
    path('categories/<uuid:category_id>/apply-defaults/', apply_category_defaults_to_assets, name='apply-category-defaults'),
    path('categories/<uuid:category_id>/preview-defaults/', preview_category_defaults_application, name='preview-category-defaults'),
    path('assets/<uuid:asset_id>/effective-parameters/', asset_effective_depreciation_parameters, name='asset-effective-parameters'),
]