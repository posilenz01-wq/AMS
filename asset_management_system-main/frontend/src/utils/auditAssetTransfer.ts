import { AuditAsset } from '../types/audit.types';

// Asset shape consumed by the bulk transfer flow (Redux selectedAssets).
export interface TransferSelectionAsset {
  id: string;
  code: string;
  name: string;
  asset_tag: string;
  asset_name: string;
  serial_number: string;
  purchase_value: string;
  category: string;
  location_detail?: { id: string; name: string };
}

// Resolve the underlying asset id (not the audit-asset record id) required by
// the transfer API. The backend may expose it under several fields.
export const resolveAuditAssetId = (asset: AuditAsset): string | undefined => {
  if (asset.asset && typeof asset.asset === 'object') {
    return asset.asset.id || asset.asset.asset_id;
  }
  if (typeof asset.asset === 'string' && asset.asset) {
    return asset.asset;
  }
  return (
    asset.asset_id || asset.asset_detail?.id || asset.asset_detail?.asset_id
  );
};

// Map selected audit assets to the shape the bulk transfer flow expects,
// dropping any asset whose underlying asset id cannot be resolved.
export const mapAuditAssetsForTransfer = (
  auditAssets: AuditAsset[]
): TransferSelectionAsset[] =>
  auditAssets
    .map((auditAsset) => {
      const assetId = resolveAuditAssetId(auditAsset);
      if (!assetId) return null;
      return {
        id: assetId,
        code: auditAsset.asset_tag || auditAsset.serial_number || '',
        name: auditAsset.asset_name || '',
        asset_tag: auditAsset.asset_tag || '',
        asset_name: auditAsset.asset_name || '',
        serial_number: auditAsset.serial_number || '',
        purchase_value: auditAsset.cost || '',
        category: auditAsset.asset_category || '',
        ...(auditAsset.location
          ? {
              location_detail: {
                id: auditAsset.location.id,
                name: auditAsset.location.name,
              },
            }
          : {}),
      };
    })
    .filter((asset): asset is TransferSelectionAsset => asset !== null);

// Destination location prepopulated on the bulk transfer form when the flow
// originates from an audit. `id` drives the API; `name` is the display label.
export interface TransferDestinationLocation {
  id: string;
  name: string;
}

// Resolve the scanned location of the selected (extra) assets. These assets
// were physically found at the scanned location, so that becomes the transfer
// destination. We take the first asset that carries a scanned location.
export const resolveScannedDestination = (
  auditAssets: AuditAsset[]
): TransferDestinationLocation | undefined => {
  for (const asset of auditAssets) {
    const detail = asset.scanned_location_detail;
    if (detail?.id) {
      return { id: detail.id, name: detail.name };
    }
  }
  return undefined;
};

// Navigation state passed to the bulk transfer page from an audit flow. The
// assets travel in the route state (not pre-seeded into Redux) so the bulk
// page can seed them on mount and reliably hide the asset selector.
export interface AuditTransferNavState {
  hideAssetSelector: true;
  presetAssets: TransferSelectionAsset[];
  // When present, the bulk form locks the destination to this scanned location.
  presetDestinationLocation?: TransferDestinationLocation;
}

export const buildAuditTransferNavState = (
  auditAssets: AuditAsset[]
): AuditTransferNavState => ({
  hideAssetSelector: true,
  presetAssets: mapAuditAssetsForTransfer(auditAssets),
  presetDestinationLocation: resolveScannedDestination(auditAssets),
});
