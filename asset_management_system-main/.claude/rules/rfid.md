---
paths:
  - "backend/apps/rfid/**"
  - "rfid-middleware/**"
  - "rfid-edge-app/**"
  - "mosquitto/**"
  - "rabbitmq/**"
---

# RFID pipeline

- Flow: edge app → MQTT (Mosquitto) → `rfid-middleware` → RabbitMQ (per-tenant queues, msgpack envelope) →
  `apps/rfid/middleware/async_worker.py` → `RFIDTransaction`.
- `msgpack` / `pika` versions must match between backend and `rfid-middleware` requirements.
- Normalize EPC IDs; `tracking_type` casing has regressed before — check it.
- Readers authenticate with an encrypted `auth_key` (16-char passwords for CR20 compatibility).
- Multi-replica workers: gate scans need the lock; cache `setup_tenant_database` results.

<!-- TODO(Balaji): reader onboarding steps, MQTT topic/ACL conventions, perf targets -->
