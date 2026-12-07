# Mosquitto MQTT Broker (Kubernetes)

Each of `mqtt-{development,uat,production,onprem}.yaml` deploys a standalone Mosquitto
broker into its namespace: a `ConfigMap` (`mosquitto.conf`), two `PersistentVolumeClaim`s,
a single-replica `Deployment`, and a `ClusterIP` `Service` (`mosquitto-service`, port 1883).
Readers publish scans to `ams/t/{tenant_id}/r/{device_id}`; `rfid-middleware` and the
backend/celery containers are the consumers/administrators — see
[`rfid-middleware/README.md`](../../../../rfid-middleware/README.md) and
[`backend/apps/core/mqtt_security/README.md`](../../../../backend/apps/core/mqtt_security/README.md).

This is a **separate broker** from the standalone local one in
[`mosquitto/README.md`](../../../../mosquitto/README.md) (used by `docker-compose.admin.yml`)
— same software, same Dynamic Security plugin design, different deployment.

## Current state: anonymous access, dynsec installed but not enforced

Every environment currently runs `allow_anonymous true`. The Dynamic Security plugin
(`plugin /usr/lib/mosquitto_dynamic_security.so`) is loaded in all four `mosquitto.conf`s,
but **no cutover has happened**: there is no admin account, no reader/consumer credentials,
and flipping `allow_anonymous` to `false` before that exists would disconnect every
currently-anonymous client (physical readers, `rfid-middleware`, backend) until each is
individually re-provisioned.

To actually cut over, mirror the two-phase bootstrap in
[`mosquitto/scripts/bootstrap-dynsec.sh`](../../../../mosquitto/scripts/bootstrap-dynsec.sh)
against the target broker:
- **Phase A** (offline): create the first dynsec admin account before/without the broker
  needing to be up.
- **Phase B** (online): create the healthcheck user, the `rfid-middleware` consumer role,
  and per-reader roles/credentials (see `mosquitto/scripts/provision-reader.sh` for why each
  reader gets its own role rather than a shared credential).

Whatever those phases write must match the K8s Secret names already wired into the
consuming deployments — `mqtt-admin-secret` (backend/celery/rfid-async-worker) and
`mqtt-consumer-secret` (rfid-middleware) — so a Phase A run should create the admin account
using the same username/password already sitting in `mqtt-admin-secret`, not a freshly
generated one.

## Storage layout

`plugin_opt_config_file /mosquitto/config/dynamic-security.json` is where the plugin
persists all of its own state (clients, roles, groups, ACLs, hashed passwords). Because it
writes to that file at runtime, it can't live in the read-only `mosquitto-config` ConfigMap
— it needs a real volume:

- `mosquitto-dynsec-pvc` is mounted at the **whole `/mosquitto/config` directory**, not just
  `dynamic-security.json` — so any companion file a bootstrap script writes there (e.g. the
  local stack's `dynamic-security.json.pw`, a plaintext admin-password reference) also
  persists across restarts, not only the one file we anticipated up front.
- `mosquitto.conf` is then layered back on top at its exact path via the ConfigMap's own
  `subPath` mount, so it stays declaratively managed through `kubectl apply` rather than
  becoming just another file someone could hand-edit on the PVC.
- `mosquitto-data-pvc` (unrelated to dynsec) backs `/mosquitto/data` — the broker's normal
  message/session persistence.

Until Phase A bootstrap runs, `dynamic-security.json` doesn't exist yet; the plugin
initializes an empty one with no admin account. Harmless while `allow_anonymous` stays
`true`.

## Known gaps

- **`MQTT_PUBLIC_HOST` on onprem** (`backend-onprem.yaml`, `rfid-async-worker-onprem.yaml`)
  is a `{{MQTT_PUBLIC_HOST}}` per-deployment placeholder — no ingress/NodePort exposes this
  broker outside the cluster today, so there's no real externally-reachable address for
  physical readers to connect to yet.
- ~~Onprem's `MQTT_TOPIC_FILTER` used the previous, deprecated `ams/rfid/tenants/+/readers/+`
  shape~~ — fixed: `rfid-middleware-onprem.yaml` and `rfid-middleware/.env.example.onprem`
  now both use `ams/t/+/r/+`, matching every other environment,
  `backend/apps/core/mqtt_security/base.py`'s `TOPIC_PREFIX = "ams/t"` (the authoritative
  source), and what `mosquitto/scripts/bootstrap-dynsec.sh`/`provision-reader.sh` actually
  grant ACLs for (verified directly against those scripts' `ams/t/+/r/+` ACL grants).
- **`mqtt-admin-secret` / `mqtt-consumer-secret` don't exist for onprem yet.** Backend,
  celery, `rfid-async-worker`, and `rfid-middleware` all reference them with
  `optional: true` on onprem specifically for this reason — they resolve to empty until
  someone creates them (as part of the dynsec cutover above).
