"""
On-prem tenant provisioning helpers.

On-prem deployments do NOT provision cloud infrastructure. Instead the admin
supplies connection details (an existing PostgreSQL instance and a MinIO/S3
bucket) in the org-create form. Those details — including secrets — are stashed
in the vault at create time under a transient "provisioning input" secret so
that NOTHING sensitive is written to the admin database.

The provisioning tasks then:
  * database_creation → read the input, build DjangoDatabaseConfig, CREATE the
    database if it does not already exist (using the supplied credentials, which
    must hold CREATEDB), TEST connectivity, and write the canonical
    `tenant-django-database-<id>` secret.
  * storage_creation  → read the input, TEST the bucket (bring-your-own creds)
    or CREATE it on the system MinIO (no creds supplied), then write the
    canonical `tenant-<provider>-storage-<id>` secret.

Only NON-secret metadata is persisted to InfraProvider.resources.
"""

import json
import logging
from dataclasses import asdict

from django.conf import settings

from apps.core.infrastructure.utils import get_vault
from apps.multi_tenancy.enums import DjangoDatabaseConfig, MinioStorageConfig

logger = logging.getLogger(__name__)


class OnPremProvisioningError(Exception):
    """Raised for on-prem provisioning failures with admin-facing context.

    Carries a descriptive message (endpoint/host/tenant) so that
    ProvisioningStepManager records something actionable in
    ProvisioningStep.error_message — parity with the Azure path.
    """


# ----------------------------------------------------------------------------
# Provisioning-input secret (transient store for admin-supplied connection data)
# ----------------------------------------------------------------------------

def provisioning_input_secret_name(org_id) -> str:
    return f"tenant-provisioning-input-{org_id}"


def onprem_metadata_resource(resource_name: str, config: dict) -> dict:
    """Return only the NON-secret metadata for an on-prem resource.

    Shaped to match the OnPrem*Resource dataclass so it round-trips cleanly
    through InfraProvider.get_database()/get_storage(). Secrets (DB password,
    storage keys) are deliberately excluded — they live only in the vault.
    """
    config = config or {}
    if resource_name == "database":
        return {
            "host": config.get("host"),
            "port": str(config.get("port") or "5432"),
            "database_name": config.get("database_name"),
            "engine": "django.db.backends.postgresql",
            "provisioned": False,
        }
    if resource_name == "storage":
        return {
            "backend_type": "minio",
            "endpoint": config.get("endpoint") or None,
            "public_endpoint": config.get("public_endpoint") or None,
            "bucket_name": config.get("bucket_name") or None,
            "secure": bool(config.get("secure", False)),
            "region": config.get("region") or None,
            "provisioned": False,
            # Explicit admin choice (default ON); locked after provisioning.
            "auto_provisioned": bool(config.get("auto_provisioned", True)),
        }
    return {}


def store_provisioning_input(org_id, resources: dict) -> str:
    """Persist admin-supplied on-prem connection input (incl. secrets) to the vault.

    Called at org-create time so secrets never touch the admin database.
    """
    return get_vault().set_secret(provisioning_input_secret_name(org_id), resources or {})


def read_provisioning_input(org_id) -> dict:
    """Read the stored on-prem connection input back from the vault."""
    raw = get_vault().get_secret(provisioning_input_secret_name(org_id))
    try:
        data = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def clear_provisioning_input(org_id) -> None:
    """Best-effort delete of the transient provisioning-input secret."""
    try:
        get_vault().delete_secret(provisioning_input_secret_name(org_id))
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Could not delete provisioning-input secret for %s: %s", org_id, exc)


# ----------------------------------------------------------------------------
# Database — create (if missing), connect & bind
# ----------------------------------------------------------------------------

def ensure_onprem_database_exists(host, port, user, password, name) -> None:
    """Create the tenant PostgreSQL database if it does not already exist.

    Connects to the server's maintenance database ('postgres') with the supplied
    credentials in AUTOCOMMIT mode (CREATE DATABASE cannot run inside a
    transaction) and issues CREATE DATABASE when the target is absent. The
    supplied user must hold the CREATEDB privilege and becomes the owner of the
    new database (so it can create the schema/tables). Idempotent: when the
    database already exists this is a no-op.

    Raises OnPremProvisioningError with actionable context on any failure.
    """
    import psycopg2
    from psycopg2 import errors, sql

    connect_timeout = getattr(settings, "ONPREM_DB_CONNECT_TIMEOUT", 10)
    conn = None
    try:
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            dbname="postgres",
            connect_timeout=connect_timeout,
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            if cur.fetchone():
                logger.info(
                    f"On-prem database '{name}' already exists on {host}:{port}; "
                    "skipping creation."
                )
                return
            try:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            except errors.DuplicateDatabase:
                # Concurrent create raced us between the check and CREATE — fine.
                logger.info(
                    f"On-prem database '{name}' created concurrently on {host}:{port}; "
                    "treating as success."
                )
                return
            logger.info(f"Created on-prem database '{name}' on {host}:{port}")
    except OnPremProvisioningError:
        raise
    except Exception as exc:
        raise OnPremProvisioningError(
            f"Could not ensure on-prem database '{name}' exists on {host}:{port} "
            f"as user '{user}': {exc}. Ensure the user has the CREATEDB privilege."
        ) from exc
    finally:
        if conn is not None:
            conn.close()


def bind_onprem_database(client_org, infra_provider, conn_config, user) -> None:
    """Bind a PostgreSQL database to the tenant: create if missing, test, store creds.

    Creates the target database if it does not already exist (using the supplied
    credentials), verifies connectivity, then persists the canonical creds.
    Raises on missing config, insufficient privileges, or an unreachable
    database (marks the step FAILED).
    """
    from apps.multi_tenancy.service import setup_tenant_database

    org_id = str(client_org.id)
    db_input = (read_provisioning_input(org_id).get("database") or {})

    host = (db_input.get("host") or "").strip()
    name = (db_input.get("database_name") or "").strip()
    db_user = (db_input.get("user") or "").strip()
    password = db_input.get("password") or ""
    port = str(db_input.get("port") or "5432").strip()

    missing = [
        label for label, value in (
            ("host", host), ("database_name", name),
            ("user", db_user), ("password", password),
        ) if not value
    ]
    if missing:
        raise OnPremProvisioningError(
            f"On-prem database configuration missing required field(s): {', '.join(missing)}"
        )

    # Create the database if it does not already exist. Uses the supplied
    # credentials (which must hold CREATEDB); no-op when the DB is present.
    ensure_onprem_database_exists(host, port, db_user, password, name)

    db_config = DjangoDatabaseConfig(
        NAME=name, USER=db_user, PASSWORD=password, HOST=host, PORT=port,
    )

    # Canonical per-tenant DB creds → vault (same shape/name as the cloud path).
    vault = get_vault()
    db_kv_uri = vault.set_secret(f"tenant-django-database-{org_id}", asdict(db_config))

    # Wire the connection configuration, then verify connectivity. Persisting
    # the URI first lets setup_tenant_database read the creds and actually
    # connect (ensure_connection raises if the DB is unreachable).
    conn_config.database_key_vault_uri = db_kv_uri
    conn_config.updated_by = user
    conn_config.save()

    client_org.refresh_from_db()
    logger.info(f"Verifying on-prem database connectivity for tenant {client_org.name}...")
    try:
        setup_tenant_database(client_org)  # raises if the database is unreachable
    except Exception as exc:
        # Wrap the raw psycopg/ensure_connection error with tenant/endpoint
        # context so the failure is actionable in the provisioning step.
        raise OnPremProvisioningError(
            f"Cannot connect to on-prem database {host}:{port}/{name} as user "
            f"'{db_user}': {exc}"
        ) from exc
    logger.info("On-prem database connectivity verified successfully")

    # Only NON-secret metadata is persisted to the resource JSON.
    infra_provider.set_resource("database", {
        "host": host,
        "port": port,
        "database_name": name,
        "engine": db_config.ENGINE,
        "provisioned": True,
    })
    infra_provider.save()


# ----------------------------------------------------------------------------
# Storage — MinIO test-or-provision
# ----------------------------------------------------------------------------

def _parse_minio_endpoint(endpoint: str, secure_default: bool = False):
    """Split a MinIO endpoint into (host[:port], secure)."""
    endpoint = (endpoint or "").strip()
    if endpoint.startswith("https://"):
        return endpoint[len("https://"):].rstrip("/"), True
    if endpoint.startswith("http://"):
        return endpoint[len("http://"):].rstrip("/"), False
    return endpoint.rstrip("/"), secure_default


def _minio_client(endpoint: str, access_key: str, secret_key: str, secure: bool, region: str | None = None):
    from minio import Minio
    host, sec = _parse_minio_endpoint(endpoint, secure)
    return Minio(host, access_key=access_key, secret_key=secret_key, secure=sec, region=region or None)


def _system_minio_admin():
    """Return (endpoint, public_endpoint, access_key, secret_key) for the system MinIO from settings.

    Config is read from Django settings only (never os.environ). The values are
    populated from env at the settings layer (settings.base.AWS_*).
    """
    endpoint = (settings.AWS_S3_ENDPOINT_URL or "").strip()
    public_endpoint = (settings.AWS_S3_PUBLIC_ENDPOINT_URL or "").strip()
    access_key = (settings.AWS_ACCESS_KEY_ID or "").strip()
    secret_key = settings.AWS_SECRET_ACCESS_KEY or ""
    return endpoint, public_endpoint, access_key, secret_key


def configure_onprem_storage(client_org, infra_provider, conn_config, user) -> None:
    """Configure tenant storage on MinIO: test supplied creds, else create the bucket.

    Raises on unreachable storage / missing system MinIO configuration.
    """
    from apps.multi_tenancy.service import ConnectionService

    org_id = str(client_org.id)
    st_input = (read_provisioning_input(org_id).get("storage") or {})

    endpoint = (st_input.get("endpoint") or "").strip()
    public_endpoint = (st_input.get("public_endpoint") or "").strip()
    bucket = (st_input.get("bucket_name") or "").strip()
    secure = bool(st_input.get("secure", False))
    region = (st_input.get("region") or "default").strip()
    access_key = (st_input.get("access_key") or "").strip()
    secret_key = (st_input.get("secret_key") or "")
    # Explicit admin choice (default ON): auto-provision on the system MinIO using
    # env creds, vs bring-your-own credentials for an existing bucket.
    auto_provisioned = bool(st_input.get("auto_provisioned", True))

    sys_endpoint, sys_public_endpoint, sys_access, sys_secret = _system_minio_admin()

    # Fall back to the system MinIO endpoint / default bucket name when blank.
    if not endpoint:
        endpoint = sys_endpoint
    if not public_endpoint:
        # Browser-facing endpoint for presigned URLs. Falls back to the system
        # default, then to `endpoint` itself (MinIOStorageBackend does the same
        # fallback, kept here too so InfraProvider.resources reflects reality).
        public_endpoint = sys_public_endpoint or endpoint
    if not bucket:
        bucket = f"ams-{client_org.slug}"

    if not endpoint:
        raise OnPremProvisioningError(
            "On-prem storage endpoint not configured. Set AWS_S3_ENDPOINT_URL "
            "or provide a storage endpoint in the infrastructure configuration."
        )

    if auto_provisioned:
        # Auto-provision the bucket using system MinIO admin creds (env). Any
        # user-typed creds are ignored in this mode.
        if not (sys_access and sys_secret):
            raise OnPremProvisioningError(
                "Auto-provision is enabled but system MinIO admin credentials "
                "(AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY) are not configured."
            )
        access_key, secret_key = sys_access, sys_secret
        logger.info(f"Auto-provisioning MinIO bucket '{bucket}' at {endpoint}...")
        try:
            client = _minio_client(endpoint, access_key, secret_key, secure, region)
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
                logger.info(f"Created MinIO bucket '{bucket}'")
            else:
                logger.info(f"MinIO bucket '{bucket}' already exists")
        except Exception as exc:
            raise OnPremProvisioningError(
                f"MinIO error at {endpoint} (bucket '{bucket}'): {exc}"
            ) from exc
    else:
        # Bring-your-own credentials → require them and test the bucket is reachable.
        if not (access_key and secret_key):
            raise OnPremProvisioningError(
                "Storage credentials (Access Key and Secret Key) are required when "
                "auto-provision is disabled."
            )
        logger.info(f"Testing supplied MinIO credentials for bucket '{bucket}' at {endpoint}...")
        try:
            client = _minio_client(endpoint, access_key, secret_key, secure, region)
            exists = client.bucket_exists(bucket)
        except Exception as exc:
            raise OnPremProvisioningError(
                f"MinIO error at {endpoint} (bucket '{bucket}'): {exc}"
            ) from exc
        if not exists:
            raise OnPremProvisioningError(
                f"MinIO bucket '{bucket}' not found at {endpoint} with the supplied credentials."
            )
        logger.info("Supplied MinIO credentials verified successfully")

    # Canonical per-tenant storage connection → vault. Shape mirrors the cloud
    # path: a dict keyed by backend_type with a `primary` flag StorageManager
    # uses to pick the active backend.
    minio_conf = MinioStorageConfig(
        endpoint=endpoint,
        access_key=access_key,
        secret_key=secret_key,
        bucket_name=bucket,
        secure=secure,
        region=region,
        public_endpoint=public_endpoint,
        primary=True,
    )
    existing_connections = ConnectionService.get_storage_connections(conn_config)
    existing_connections["minio"] = asdict(minio_conf)

    vault = get_vault()
    storage_kv_uri = vault.set_secret(
        f"tenant-{infra_provider.provider}-storage-{org_id}", existing_connections
    )

    # Only NON-secret metadata is persisted to the resource JSON. auto_provisioned
    # drives edit-time locking of connection/credential fields (system-managed bucket).
    infra_provider.set_resource("storage", {
        "backend_type": "minio",
        "endpoint": endpoint,
        "public_endpoint": public_endpoint,
        "bucket_name": bucket,
        "secure": secure,
        "region": region,
        "provisioned": True,
        "auto_provisioned": auto_provisioned,
    })
    infra_provider.save()

    conn_config.storage_key_vault_uri = storage_kv_uri
    conn_config.updated_by = user
    conn_config.save()
