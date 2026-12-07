import type { FetchBaseQueryMeta } from '@reduxjs/toolkit/query/react';

/**
 * Result of a DELETE on an entity whose deletion can be gated by an approval
 * workflow (e.g. Asset → Delete, Location → Delete).
 *
 * The backend answers 204 No Content when the record is deleted immediately,
 * or 202 Accepted when a matching workflow template intercepted the delete and
 * sent it for approval. In the 202 case the record still exists until the
 * request is approved, so callers must not report it as deleted.
 */
export interface WorkflowAwareDeleteResult {
  pendingApproval: boolean;
}

export const toWorkflowAwareDeleteResult = (
  _response: unknown,
  meta: unknown
): WorkflowAwareDeleteResult => ({
  pendingApproval: (meta as FetchBaseQueryMeta | undefined)?.response?.status === 202,
});
