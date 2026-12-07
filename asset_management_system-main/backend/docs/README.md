# Backend Docs

Reference documentation for the Django backend, kept alongside the code it
describes. This is separate from the mkdocs site at the repo root (`docs/`)
— these are standalone notes for whoever's touching the relevant area.

## Testing

- [pytest.md](pytest.md) — pytest setup, commands, fixtures, and the
  multi-tenant test database (`TenantTestCase`/`TenantAPITestCase`, the
  fixed test tenant, `TenantDatabaseRouter` requirements).

## Real-time / WebSockets

- [WEBSOCKET_ARCHITECTURE.md](WEBSOCKET_ARCHITECTURE.md) — how Django
  Channels + Redis wire up in-app notifications and RFID scanning; the
  "why", and how to connect a new client.
- [NOTIFICATIONS_API_REFERENCE.md](NOTIFICATIONS_API_REFERENCE.md) — flat
  endpoint reference for the `ws/events/` socket, device registration, and
  the notification REST API; the "what" - companion to the architecture doc
  above.

## Auth0

- [auth0_organization_creation.md](auth0_organization_creation.md) —
  `POST /api/v1/users/auth0/organizations/create-and-invite`: create an
  Auth0 organization and invite its admin.
- [auth0_organization_listing.md](auth0_organization_listing.md) —
  `GET /api/organizations/list`: paginated Auth0 organization listing.
- [auth0_user_creation.md](auth0_user_creation.md) — direct Auth0 user
  creation with company metadata.
- [auth0_user_invitation.md](auth0_user_invitation.md) — invite-based Auth0
  user onboarding (email invite instead of direct creation).

## Assets

- [asset_s3_upload_and_tags.md](asset_s3_upload_and_tags.md) — S3
  document/image upload, tagging, and extra attributes on asset creation.
- [asset_status_visualization_api.md](asset_status_visualization_api.md) —
  endpoints backing the asset status/condition/location dashboard charts.

## Data model

- [user_uuid_migration.md](user_uuid_migration.md) — the User model's move
  to a UUID primary key, and admin user initialization.
