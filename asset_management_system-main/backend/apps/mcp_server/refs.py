"""
Opaque references: the AI never sees a raw UUID.

Every id that leaves a tool (asset id, user id, role id, filter option id, ids inside custom-field
values or URLs...) is replaced by a reference such as `ref_<43 chars>`; every reference the AI sends
back (filters, get_asset(asset_id)...) is turned into the real UUID before the API is called.

Design (see .claude/rules/mcp-server.md):
  * Stateless - the reference IS the encrypted id, so N replicas need no shared store and nothing
    expires mid-conversation. AES-SIV (deterministic + authenticated): the same id gives the same
    reference for the same user, so the AI can compare / de-duplicate; any tampering is detected.
  * Bound to the caller: the associated data is (token `sub`, token `org_id`). A reference copied to
    another user or tenant does not decode. This is NOT an authorization mechanism - visibility is still
    decided by the API (call_view); a reference only hides the id from the model.
  * Applied centrally: `runtime.run_as_user` runs `encode_refs` on EVERY tool result (so a new tool cannot
    forget) and tools call `decode_refs` on the arguments that can carry ids.
  * Raw UUIDs typed by a human (pasted into the chat) are still accepted on input and passed through.
  * Key: HKDF(SECRET_KEY, info="ams-mcp-refs-v1"). Rotating SECRET_KEY invalidates references; they are
    only meant to live for a conversation.
"""

import base64
import re
import uuid
from functools import lru_cache
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESSIV
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from fastmcp.exceptions import ToolError

REF_PREFIX = "ref_"
_B64_LEN = 43  # 32 bytes (16-byte SIV tag + 16-byte uuid) -> 43 base64url chars, unpadded

_UUID_RE = re.compile(
    r"(?<![0-9A-Za-z-])[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}(?![0-9A-Za-z-])"
)
_REF_RE = re.compile(rf"(?<![0-9A-Za-z_-]){REF_PREFIX}[A-Za-z0-9_-]{{{_B64_LEN}}}(?![0-9A-Za-z_-])")

INVALID_REF_MESSAGE = (
    "Invalid reference. References only work for the user who received them - run the search or "
    "lookup again to get fresh ones."
)


class RefError(ValueError):
    """A reference could not be decoded for this caller."""


@lru_cache(maxsize=1)
def _key() -> bytes:
    from django.conf import settings

    return HKDF(
        algorithm=hashes.SHA256(), length=64, salt=None, info=b"ams-mcp-refs-v1"
    ).derive(settings.SECRET_KEY.encode())


class RefCodec:
    """Encode/decode references for one caller (token `sub` + `org_id`)."""

    def __init__(self, subject: str, org_id: str):
        self._ad = [str(subject or "").encode(), str(org_id or "").encode()]
        self._siv = AESSIV(_key())

    def encode(self, value: str) -> str:
        raw = self._siv.encrypt(uuid.UUID(value).bytes, self._ad)
        return REF_PREFIX + base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    def decode(self, ref: str) -> str:
        try:
            raw = base64.urlsafe_b64decode(ref[len(REF_PREFIX):] + "=")
            return str(uuid.UUID(bytes=self._siv.decrypt(raw, self._ad)))
        except (InvalidTag, ValueError) as exc:
            raise RefError("bad reference") from exc


def codec_for(claims: dict | None) -> RefCodec:
    claims = claims or {}
    return RefCodec(claims.get("sub", ""), claims.get("org_id", ""))


def _walk(obj: Any, fn) -> Any:
    """Apply `fn` to every string (dict keys and values included) in a nested structure."""
    if isinstance(obj, str):
        return fn(obj)
    if isinstance(obj, dict):
        return {(fn(k) if isinstance(k, str) else k): _walk(v, fn) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_walk(v, fn) for v in obj]
    return obj


def masking_enabled() -> bool:
    """MCP_MASK_IDS (default true). When false, ids pass through untouched in both directions."""
    from .config import get_config

    return get_config().mask_ids


def encode_refs(obj: Any, claims: dict | None) -> Any:
    """Replace every UUID anywhere in a tool result with this caller's reference."""
    if not masking_enabled():
        return obj
    codec = codec_for(claims)
    return _walk(obj, lambda s: _UUID_RE.sub(lambda m: codec.encode(m.group(0)), s))


def decode_refs(obj: Any, claims: dict | None = None) -> Any:
    """
    Replace every reference in tool ARGUMENTS with the real UUID. A reference that does not decode for
    this caller (tampered, or issued to someone else) is a clear client error - never passed on.
    Raw UUIDs and everything else pass through untouched. `claims` defaults to the current request's token.
    """
    if not masking_enabled():
        return obj
    if claims is None:
        from . import runtime

        token = runtime.get_access_token()
        claims = (token.claims if token else None) or {}
    codec = codec_for(claims)

    def _dec(s: str) -> str:
        def _one(m):
            try:
                return codec.decode(m.group(0))
            except RefError:
                raise ToolError(INVALID_REF_MESSAGE) from None

        return _REF_RE.sub(_one, s)

    return _walk(obj, _dec)
