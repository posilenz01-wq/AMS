"""
Exceptions for apps.core.mqtt_security.

Every broker implementation raises only these, never a raw exception from its
underlying transport (paho.mqtt.MQTTException, requests.HTTPError, ...) -
callers of MQTTSecurityBroker should never need to know which broker they're
talking to.
"""


class MQTTSecurityError(Exception):
    """Base class for every exception raised by apps.core.mqtt_security."""


class BrokerConnectionError(MQTTSecurityError):
    """Raised when a broker implementation can't establish or maintain its admin connection/session."""


class BrokerTimeoutError(MQTTSecurityError):
    """
    Raised when a command was sent but no response arrived in time. Kept
    distinct from BrokerCommandError (an explicit error response) on purpose:
    callers like MQTTSecurityBroker.*_exists() must not treat "we don't know"
    the same as "confirmed absent" - see MosquittoDynSecBroker._get().
    """


class BrokerCommandError(MQTTSecurityError):
    """
    Raised when the broker explicitly rejects an administrative command (the
    dynsec plugin's response carries an "error" field, EMQX's API returns a
    non-2xx status, ...). Carries the broker's own error message where available.
    """


class BrokerVerificationError(MQTTSecurityError):
    """
    Raised when a command reported success but a read-back check
    (client_exists/role_exists/group_exists) didn't find the expected state
    afterwards. See MosquittoDynSecBroker's module docstring for why this
    read-back exists instead of trusting the response payload alone.
    """
