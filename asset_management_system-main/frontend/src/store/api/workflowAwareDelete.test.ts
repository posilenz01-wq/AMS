import { describe, expect, it } from 'vitest';
import { toWorkflowAwareDeleteResult } from './workflowAwareDelete';

const metaWithStatus = (status: number) => ({
  request: new Request('http://localhost/api/assets/1/', { method: 'DELETE' }),
  response: new Response(null, { status }),
});

describe('toWorkflowAwareDeleteResult', () => {
  it('flags a 202 Accepted response as pending approval', () => {
    const body = { success: true, transaction: { id: 't1', status: 'pending' } };
    expect(toWorkflowAwareDeleteResult(body, metaWithStatus(202))).toEqual({ pendingApproval: true });
  });

  it('treats a 204 No Content response as a completed delete', () => {
    expect(toWorkflowAwareDeleteResult(null, metaWithStatus(204))).toEqual({ pendingApproval: false });
  });

  it('treats a 200 OK response as a completed delete', () => {
    expect(toWorkflowAwareDeleteResult({}, metaWithStatus(200))).toEqual({ pendingApproval: false });
  });

  it('defaults to a completed delete when meta is missing', () => {
    expect(toWorkflowAwareDeleteResult(null, undefined)).toEqual({ pendingApproval: false });
  });
});
