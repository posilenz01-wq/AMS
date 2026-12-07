# Helper module for core utilities

# Function to convert the Level-1 payload to json if it is in string format 
# Form data to json conversion
import json
import logging
from django.core.serializers.json import DjangoJSONEncoder

logger = logging.getLogger(__name__)


def convert_level1_payload_to_json(data:dict, exclude_fields=None, raise_exception:bool=False)-> dict:
    """
    Converts string values in a dictionary to JSON objects if they are valid JSON strings.

    Args:
        data (dict): The input dictionary containing key-value pairs where values might be JSON strings.
        exclude_fields (list, optional): List of field names to exclude from JSON conversion. Defaults to None.
        raise_exception (bool, optional): If True, raises ValueError for invalid JSON strings. 
                                        If False, silently keeps the original string value. Defaults to False.

    Returns:
        dict: The dictionary with string values converted to JSON objects where applicable.
        
    Raises:
        ValueError: If raise_exception is True and an invalid JSON string is encountered.
    """
    
    for key, value in data.items():
        if exclude_fields and key in exclude_fields:
            continue
        
        if isinstance(value, str):
            try:
                data[key] = json.loads(value)
            except json.JSONDecodeError:
                if raise_exception:
                    raise ValueError("Invalid JSON string provided for Level-1 payload.")
                logger.warning(f"Field '{key}' is not a valid JSON string. Keeping original value.")
    
    return data

class WorkflowExtendedEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if hasattr(obj, 'id'):
            return str(obj.id)
        return super().default(obj)

def parse_data_object(data):
    return json.loads(json.dumps(data, cls=WorkflowExtendedEncoder))


def generate_delete_hash(length:int=32)->str:
    """
    Generate a hash for a deleted instance based on its specified fields.

    This function generates a unique hash value that can be appended to \
        certain fields of an instance when it is marked as deleted.
    """
    if length > 32:
        length = 32  # Limit length to 32 characters to fit within typical field constraints

    import uuid
    return f"[DEL-{uuid.uuid4().hex[:length]}]"


def reparse_epc(raw: str) -> str:
    """
    Mobile double-encodes each hex digit as its own ASCII hex code before
    transmitting (e.g. true digit '0' -> ASCII 0x30 -> sent as wire text "30").
    bytes.fromhex(raw).decode('ascii') reverses that and recovers the
    true digit string (e.g. received "30" -> reparsed "0").
    Falls back to the raw value if reparse isn't possible.
    """
    try:
        reparsed = bytes.fromhex(raw).decode('ascii')
        return reparsed
    except (ValueError, UnicodeDecodeError):
        # odd-length string, non-hex chars, or non-ASCII bytes -> can't reparse
        return raw.upper()


# ── Identity provider (Authentik) id helpers ───────────────────────────────────
# Authentik exposes two identifiers per user: an integer ``pk`` (needed for CRUD
# and group membership) and a ``uuid`` (emitted as the OIDC ``sub`` claim used for
# login matching). We store the uuid/subject in ``auth0_user_id`` and the pk in
# ``idp_reference``. These helpers centralise the pk/uuid type-mismatch handling.

def split_authentik_identifiers(authentik_user: dict):
    """Split an Authentik user API response into ``(subject, reference)``.

    subject   -> user's uuid; stored in ``auth0_user_id`` (OIDC ``sub`` login match).
                 Falls back to the pk when the uuid is absent.
    reference -> integer pk as a string; stored in ``idp_reference`` for CRUD/groups.
    """
    pk = authentik_user.get('pk')
    uuid_val = authentik_user.get('uuid')
    reference = str(pk) if pk is not None else None
    subject = str(uuid_val) if uuid_val else reference
    return subject, reference


def resolve_idp_pk(user):
    """Return the integer Authentik pk for CRUD/group calls, or ``None``.

    Reads ``idp_reference``. Returns ``None`` (rather than crashing on
    ``int(uuid)``) when it is missing or non-numeric, so callers can no-op.
    """
    try:
        return int(getattr(user, 'idp_reference', None))
    except (TypeError, ValueError):
        return None


def idp_user_reference(user):
    """Identifier to hand the IDP management client for CRUD/group ops.

    Prefers ``idp_reference`` (the Authentik pk); falls back to ``auth0_user_id``
    so the Auth0 path (where ``idp_reference`` is unused) is unchanged.
    """
    return getattr(user, 'idp_reference', None) or user.auth0_user_id
