"""
RFID services package.

Re-exports the service classes defined in apps/rfid/service.py (singular module,
predates this package) so existing cross-app imports of the form
`from apps.rfid.services import X` keep working.
"""

from ..service import RFIDMovementValidationService
from .gate_scan_matching_service import GateMatchOutcome, GateScanMatchingService

# TODO(rfid-cleanup): VehicleTransferMatchingService was removed from apps.rfid.service (it
# depended on the now-removed AssetMovement/VehicleMovement models and had no live caller — see
# the TODO left in apps/rfid/service.py for details), so it is no longer re-exported here either.

__all__ = [
    "RFIDMovementValidationService",
    "GateMatchOutcome",
    "GateScanMatchingService",
]
