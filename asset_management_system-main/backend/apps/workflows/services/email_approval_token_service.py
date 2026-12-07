"""
Utility for encoding and decoding email-based workflow approval tokens.

The token is a URL-safe base64 encoded JSON blob carrying {task_id, action}.
Security is provided by Auth0 authentication on the frontend — the existing
API permission checks then enforce that the authenticated user may act on the task.
"""

import base64
import json


def encode_email_action_token(task_id, action: str) -> str:
    """
    Encode task_id and action into a URL-safe base64 token for use in email links.

    Args:
        task_id: UUID of the ApprovalTask.
        action: 'approve' or 'decline'.

    Returns:
        URL-safe base64 string (no padding).
    """
    payload = {'task_id': str(task_id), 'action': action}
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')


def decode_email_action_token(token: str) -> dict:
    """
    Decode a token produced by encode_email_action_token.

    Args:
        token: URL-safe base64 string.

    Returns:
        Dict with 'task_id' (str) and 'action' (str).

    Raises:
        ValueError: If the token is malformed or cannot be decoded.
    """
    try:
        padded = token + '=' * (-len(token) % 4)
        return json.loads(base64.urlsafe_b64decode(padded).decode())
    except Exception as exc:
        raise ValueError(f"Invalid email approval token: {exc}") from exc
