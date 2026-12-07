"""
Tests for validate_asset delete guards.

VAMSG-1768: completed / rejected / cancelled transfers are history and must not
block asset deletion; only transfers still in flight should.

VAMSG-1774: an asset with an open (draft, pending or approved) disposal request
must not be deletable.
"""

from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError

from apps.assets.disposals.models import DisposalStatus
from apps.assets.transfers.models import TransferStatus
from apps.assets.validators import validate_asset


def _model(exists=False):
    """Mock model whose objects.filter(...).exists() returns ``exists``."""
    model = MagicMock()
    model.objects.filter.return_value.exists.return_value = exists
    return model


@pytest.fixture
def models():
    mocks = {
        'asset': _model(),
        'detail': _model(),
        'history': _model(),
        'schedule': _model(),
        'activity': _model(),
        'condition': _model(),
        'audit_asset': _model(),
    }
    # validate_asset checks workflow conditions via WorkflowCondition.is_referenced(),
    # not objects.filter().exists(), so it needs its own falsy default.
    mocks['condition'].is_referenced.return_value = False
    with patch('apps.assets.models.Asset', mocks['asset']), \
            patch('apps.assets.transfers.models.AssetTransferRequestDetail', mocks['detail']), \
            patch('apps.assets.transfers.models.AssetTransferHistory', mocks['history']), \
            patch('apps.schedule.models.Schedule', mocks['schedule']), \
            patch('apps.schedule.models.Activity', mocks['activity']), \
            patch('apps.workflows.models.WorkflowCondition', mocks['condition']), \
            patch('apps.audits.models.AuditAsset', mocks['audit_asset']), \
            patch('apps.assets.concurrency_service.AssetConcurrencyService.open_disposal_asset_ids',
                  return_value=set()) as open_disposals:
        mocks['open_disposals'] = open_disposals
        yield mocks


def test_open_statuses_exclude_finished_transfers():
    open_statuses = TransferStatus.open_statuses()
    for finished in (TransferStatus.COMPLETED, TransferStatus.REJECTED, TransferStatus.CANCELLED):
        assert finished not in open_statuses


def test_transfer_detail_check_only_counts_open_transfers(models):
    asset = MagicMock()

    validate_asset(asset)

    models['detail'].objects.filter.assert_called_once_with(
        asset=asset,
        transfer_request__status__in=TransferStatus.open_statuses(),
    )


def test_transfer_history_check_only_counts_open_transfers(models):
    asset = MagicMock()

    validate_asset(asset)

    models['history'].objects.filter.assert_called_once_with(
        asset=asset,
        status__in=TransferStatus.open_statuses(),
    )


def test_asset_with_only_finished_transfers_can_be_deleted(models):
    # Finished transfers are filtered out by the status__in clause, so both
    # transfer querysets come back empty and no error is raised.
    validate_asset(MagicMock())


def test_asset_with_open_transfer_is_blocked(models):
    models['detail'].objects.filter.return_value.exists.return_value = True

    with pytest.raises(ValidationError, match='asset transfer request details'):
        validate_asset(MagicMock())


def test_asset_with_open_transfer_history_is_blocked(models):
    models['history'].objects.filter.return_value.exists.return_value = True

    with pytest.raises(ValidationError, match='asset transfer history'):
        validate_asset(MagicMock())


def test_open_statuses_exclude_finished_disposals():
    open_statuses = DisposalStatus.open_statuses()
    for finished in (DisposalStatus.COMPLETED, DisposalStatus.REJECTED, DisposalStatus.CANCELLED):
        assert finished not in open_statuses
    for in_flight in (DisposalStatus.DRAFT, DisposalStatus.PENDING, DisposalStatus.APPROVED):
        assert in_flight in open_statuses


def test_disposal_check_looks_up_this_asset(models):
    asset = MagicMock()

    validate_asset(asset)

    models['open_disposals'].assert_called_once_with([asset.id])


def test_asset_with_open_disposal_is_blocked(models):
    models['open_disposals'].return_value = {'asset-1'}

    with pytest.raises(ValidationError, match='pending disposal request'):
        validate_asset(MagicMock(id='asset-1'))
