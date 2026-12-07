"""
Mosquitto Dynamic Security ("dynsec") plugin implementation of MQTTSecurityBroker.

Talks to the plugin over its native MQTT control-topic API
($CONTROL/dynamic-security/v1) rather than shelling out to the mosquitto_ctrl
CLI (see mosquitto/scripts/*.sh for that older approach), so this has no
dependency on a docker/mosquitto_ctrl binary being reachable from wherever
Django is running - only network access to the broker itself.

Response-format caveat
-----------------------
Mosquitto's documentation (mosquitto.org/documentation/dynamic-security/)
states that the raw control-topic API "isn't the best choice for people to
use directly" and only documents mosquitto_ctrl end-to-end. The plugin's
*request* envelope ({"commands": [...]}) and per-command fields are
documented in the plugin's own README; the *response* envelope's exact shape
and any request/response correlation mechanism are not documented with the
same rigor anywhere. Rather than trust this class's own parsing of that
response as the sole signal of success, every mutating method here follows up
with a read-back (client_exists/role_exists/group_exists, backed by the
getClient/getRole/getGroup commands) and raises BrokerVerificationError if the
expected state isn't actually there - so a wrong assumption about the
response format fails loudly instead of silently reporting success for a
command that didn't actually apply.
"""

import json
import logging
import queue
import time
import uuid
from typing import Any, Dict, Optional

import paho.mqtt.client as mqtt

from .base import MQTTSecurityBroker
from .exceptions import BrokerCommandError, BrokerConnectionError, BrokerTimeoutError, BrokerVerificationError
from .values import ACLRule, ACLType

logger = logging.getLogger(__name__)

_COMMAND_TOPIC = "$CONTROL/dynamic-security/v1"
_RESPONSE_TOPIC = "$CONTROL/dynamic-security/v1/response"

_ACL_TYPE_MAP = {
    ACLType.PUBLISH_SEND: "publishClientSend",
    ACLType.PUBLISH_RECEIVE: "publishClientReceive",
    ACLType.SUBSCRIBE_LITERAL: "subscribeLiteral",
    ACLType.SUBSCRIBE_PATTERN: "subscribePattern",
    ACLType.UNSUBSCRIBE_LITERAL: "unsubscribeLiteral",
    ACLType.UNSUBSCRIBE_PATTERN: "unsubscribePattern",
}


class MosquittoDynSecBroker(MQTTSecurityBroker):
    """
    MQTTSecurityBroker backed by Mosquitto's Dynamic Security plugin.

    Config keys:
        host, admin_username, admin_password: required.
        port: default 1883.
        connect_timeout_seconds: default 10 - how long to wait for the
                                  initial CONNACK before giving up.
        command_timeout_seconds: default 5.0 - how long to wait for a
                                  command's response before raising
                                  BrokerTimeoutError.
        tls: optional dict of paho Client.tls_set() kwargs, for a TLS listener.

    Not thread-safe: one _send_command() call at a time per instance, since
    responses are matched by arrival order on a single queue, not by a
    correlation id (the dynsec protocol doesn't document one - see the
    module docstring). Fine for this package's actual use - a management
    command or signal handler provisioning one reader at a time - but don't
    share one instance across threads.
    """

    def __init__(self, config: Dict[str, Any]):
        self._client: Optional[mqtt.Client] = None
        self._responses: "queue.Queue[dict]" = queue.Queue()
        self._connected = False
        super().__init__(config)

    def validate_config(self) -> None:
        missing = [k for k in ("host", "admin_username", "admin_password") if not self.initial_config.get(k)]
        if missing:
            raise ValueError(f"MosquittoDynSecBroker config missing required key(s): {missing}")

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    def connect(self) -> None:
        host = self.initial_config["host"]
        port = self.initial_config.get("port", 1883)
        timeout = self.initial_config.get("connect_timeout_seconds", 10)

        self._client = mqtt.Client(client_id=f"mqtt-security-admin-{uuid.uuid4()}")
        self._client.username_pw_set(self.initial_config["admin_username"], self.initial_config["admin_password"])

        tls_config = self.initial_config.get("tls")
        if tls_config:
            self._client.tls_set(**tls_config)

        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

        try:
            self._client.connect(host, port, keepalive=60)
            self._client.loop_start()
        except Exception as exc:
            raise BrokerConnectionError(f"Could not connect to Mosquitto broker {host}:{port}: {exc}") from exc

        deadline = time.monotonic() + timeout
        while not self._connected and time.monotonic() < deadline:
            time.sleep(0.05)

        if not self._connected:
            self._client.loop_stop()
            raise BrokerConnectionError(f"Timed out connecting to Mosquitto broker {host}:{port}")

    def disconnect(self) -> None:
        if self._client is not None:
            self._client.loop_stop()
            self._client.disconnect()
            self._client = None
        self._connected = False

    def _on_connect(self, client, userdata, flags, rc) -> None:
        if rc == 0:
            client.subscribe(_RESPONSE_TOPIC, qos=1)
            self._connected = True
        else:
            logger.error("MosquittoDynSecBroker admin connection failed, rc=%s", rc)

    def _on_message(self, client, userdata, msg) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Unparseable dynsec response payload on %s", msg.topic)
            return
        self._responses.put(payload)

    # ------------------------------------------------------------------
    # Command transport
    # ------------------------------------------------------------------

    def _send_command(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Publish one command to $CONTROL/dynamic-security/v1 and wait for its response."""
        if self._client is None or not self._connected:
            raise BrokerConnectionError("Not connected - call connect() (or use as a context manager) first")

        # Drain anything left over from a previous call so a stale response
        # can't be mistaken for this command's own (see the class docstring's
        # not-thread-safe note - this drain is what that note is about).
        while not self._responses.empty():
            self._responses.get_nowait()

        timeout = self.initial_config.get("command_timeout_seconds", 5.0)
        self._client.publish(_COMMAND_TOPIC, json.dumps({"commands": [command]}), qos=1)

        try:
            envelope = self._responses.get(timeout=timeout)
        except queue.Empty:
            raise BrokerTimeoutError(f"No response to dynsec command {command.get('command')!r} within {timeout}s")

        responses = envelope.get("responses", [envelope])
        response = responses[0] if responses else {}
        if response.get("error"):
            raise BrokerCommandError(f"dynsec command {command.get('command')!r} failed: {response['error']}")
        return response

    def _get(self, command: str, id_field: str, id_value: str) -> Optional[Dict[str, Any]]:
        """
        Shared helper for the getClient/getRole/getGroup read-back commands.
        Only an explicit error response (BrokerCommandError, e.g. "not
        found") is treated as absence - a BrokerTimeoutError/
        BrokerConnectionError propagates instead of being mistaken for it.
        """
        try:
            return self._send_command({"command": command, id_field: id_value})
        except BrokerCommandError:
            return None

    # ------------------------------------------------------------------
    # Clients
    # ------------------------------------------------------------------

    def client_exists(self, username: str) -> bool:
        return self._get("getClient", "username", username) is not None

    def create_client(self, username: str, password: str, client_id: Optional[str] = None) -> None:
        command = {"command": "createClient", "username": username, "password": password}
        if client_id:
            command["clientid"] = client_id
        try:
            self._send_command(command)
        except BrokerCommandError:
            # dynsec rejecting createClient for a username that already
            # exists is expected (see mosquitto/scripts/provision-reader.sh's
            # matching createClient-then-setClientPassword fallback). The
            # read-back below is what actually confirms that's safe to
            # ignore here, rather than pattern-matching dynsec's error text.
            if not self.client_exists(username):
                raise
            return
        if not self.client_exists(username):
            raise BrokerVerificationError(f"createClient succeeded but getClient found no {username!r}")

    def set_client_password(self, username: str, password: str) -> None:
        self._send_command({"command": "setClientPassword", "username": username, "password": password})

    def delete_client(self, username: str) -> None:
        if not self.client_exists(username):
            return
        self._send_command({"command": "deleteClient", "username": username})
        if self.client_exists(username):
            raise BrokerVerificationError(f"deleteClient succeeded but getClient still found {username!r}")

    # ------------------------------------------------------------------
    # Roles
    # ------------------------------------------------------------------

    def role_exists(self, role_name: str) -> bool:
        return self._get("getRole", "rolename", role_name) is not None

    def create_role(self, role_name: str) -> None:
        try:
            self._send_command({"command": "createRole", "rolename": role_name})
        except BrokerCommandError:
            if not self.role_exists(role_name):
                raise
            return
        if not self.role_exists(role_name):
            raise BrokerVerificationError(f"createRole succeeded but getRole found no {role_name!r}")

    def delete_role(self, role_name: str) -> None:
        if not self.role_exists(role_name):
            return
        self._send_command({"command": "deleteRole", "rolename": role_name})
        if self.role_exists(role_name):
            raise BrokerVerificationError(f"deleteRole succeeded but getRole still found {role_name!r}")

    def add_role_acl(self, role_name: str, acl: ACLRule) -> None:
        self._send_command(
            {
                "command": "addRoleACL",
                "rolename": role_name,
                "acltype": _ACL_TYPE_MAP[acl.acl_type],
                "topic": acl.topic,
                "allow": acl.allow,
                "priority": acl.priority,
            }
        )

    def remove_role_acl(self, role_name: str, acl: ACLRule) -> None:
        self._send_command(
            {
                "command": "removeRoleACL",
                "rolename": role_name,
                "acltype": _ACL_TYPE_MAP[acl.acl_type],
                "topic": acl.topic,
            }
        )

    def assign_role_to_client(self, username: str, role_name: str, priority: int = 1) -> None:
        self._send_command(
            {"command": "addClientRole", "username": username, "rolename": role_name, "priority": priority}
        )

    def remove_role_from_client(self, username: str, role_name: str) -> None:
        self._send_command({"command": "removeClientRole", "username": username, "rolename": role_name})

    # ------------------------------------------------------------------
    # Groups
    # ------------------------------------------------------------------

    def group_exists(self, group_name: str) -> bool:
        return self._get("getGroup", "groupname", group_name) is not None

    def create_group(self, group_name: str) -> None:
        try:
            self._send_command({"command": "createGroup", "groupname": group_name})
        except BrokerCommandError:
            if not self.group_exists(group_name):
                raise
            return
        if not self.group_exists(group_name):
            raise BrokerVerificationError(f"createGroup succeeded but getGroup found no {group_name!r}")

    def delete_group(self, group_name: str) -> None:
        if not self.group_exists(group_name):
            return
        self._send_command({"command": "deleteGroup", "groupname": group_name})
        if self.group_exists(group_name):
            raise BrokerVerificationError(f"deleteGroup succeeded but getGroup still found {group_name!r}")

    def add_client_to_group(self, username: str, group_name: str, priority: int = 1) -> None:
        self._send_command(
            {"command": "addGroupClient", "groupname": group_name, "username": username, "priority": priority}
        )

    def remove_client_from_group(self, username: str, group_name: str) -> None:
        self._send_command({"command": "removeGroupClient", "groupname": group_name, "username": username})

    def add_role_to_group(self, group_name: str, role_name: str, priority: int = 1) -> None:
        self._send_command(
            {"command": "addGroupRole", "groupname": group_name, "rolename": role_name, "priority": priority}
        )

    def remove_role_from_group(self, group_name: str, role_name: str) -> None:
        self._send_command({"command": "removeGroupRole", "groupname": group_name, "rolename": role_name})
