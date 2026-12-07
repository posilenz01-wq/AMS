"""
EMQX implementation of MQTTSecurityBroker - STRUCTURAL STUB, not yet functional.

Every method below has the correct signature and sits in the right place in
the MQTTSecurityBroker hierarchy, and its docstring names the exact EMQX v5
HTTP API endpoint it would call - but each one raises NotImplementedError.
There's no EMQX deployment in this system to build and test this against yet,
so this exists to prove the abstraction actually covers EMQX's very different
transport (HTTP REST with API-key auth, not MQTT control topics) without
pretending to work. See mosquitto.py for a working reference implementation
of the same interface.

EMQX's access-control model doesn't map 1:1 onto Mosquitto dynsec's
role/group vocabulary - notably, EMQX has no first-class "role" object shared
across multiple clients the way dynsec does; ACL rules attach directly to a
username/clientid. The mapping once this is implemented for real:

    tenant group          -> no built-in EMQX equivalent; likely a naming
                              convention (a shared prefix on usernames) rather
                              than an actual group object
    reader role + client  -> POST .../authentication/password_based:
                              built_in_database/users (the client) plus
                              POST .../authorization/sources/built_in_database
                              /rules/users/{username} (that client's own rule
                              list, standing in for what dynsec calls a role)
    consumer role + client -> the same two calls, with a wildcard rule

See README.md in this package for the full picture.
"""

from typing import Any, Dict, Optional

from .base import MQTTSecurityBroker
from .values import ACLRule

_NOT_IMPLEMENTED = "EMQXSecurityBroker is a structural stub - see module docstring"


class EMQXSecurityBroker(MQTTSecurityBroker):
    """
    Config keys (once implemented):
        api_base_url: e.g. "https://emqx.example.com:18083/api/v5"
        api_key, api_secret: EMQX API-key auth credentials
    """

    def validate_config(self) -> None:
        missing = [k for k in ("api_base_url", "api_key", "api_secret") if not self.initial_config.get(k)]
        if missing:
            raise ValueError(f"EMQXSecurityBroker config missing required key(s): {missing}")

    def connect(self) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def disconnect(self) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def client_exists(self, username: str) -> bool:
        """GET /authentication/password_based:built_in_database/users/{username}"""
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def create_client(self, username: str, password: str, client_id: Optional[str] = None) -> None:
        """POST /authentication/password_based:built_in_database/users"""
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def set_client_password(self, username: str, password: str) -> None:
        """PUT /authentication/password_based:built_in_database/users/{username}"""
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def delete_client(self, username: str) -> None:
        """DELETE /authentication/password_based:built_in_database/users/{username}"""
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def role_exists(self, role_name: str) -> bool:
        """
        No native equivalent - see module docstring. Once implemented, this
        package's "role" concept becomes a naming convention over a client's
        own rule list rather than a real broker object.
        """
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def create_role(self, role_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def delete_role(self, role_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def add_role_acl(self, role_name: str, acl: ACLRule) -> None:
        """POST /authorization/sources/built_in_database/rules/users/{username}"""
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def remove_role_acl(self, role_name: str, acl: ACLRule) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def assign_role_to_client(self, username: str, role_name: str, priority: int = 1) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def remove_role_from_client(self, username: str, role_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def group_exists(self, group_name: str) -> bool:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def create_group(self, group_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def delete_group(self, group_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def add_client_to_group(self, username: str, group_name: str, priority: int = 1) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def remove_client_from_group(self, username: str, group_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def add_role_to_group(self, group_name: str, role_name: str, priority: int = 1) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)

    def remove_role_from_group(self, group_name: str, role_name: str) -> None:
        raise NotImplementedError(_NOT_IMPLEMENTED)
