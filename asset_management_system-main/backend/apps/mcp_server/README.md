# AMS MCP Server

Lets AI assistants (Claude, ChatGPT, Microsoft Copilot) query AMS **as the signed-in user**.
Cloud (Azure + Auth0) first; on-prem (Authentik) is a later phase.

## Architecture

```
AI client ──(1) POST /mcp, no token──────────────▶ MCP server (this package)
          ◀─(2) 401 + WWW-Authenticate: resource_metadata=…
          ──(3) GET /.well-known/oauth-protected-resource/mcp ─▶ names Auth0 as the auth server
          ──(4) OAuth 2.1 auth-code + PKCE ───────▶ Auth0   (client pre-registered by script)
          ──(5) POST /mcp  Authorization: Bearer <Auth0 token, aud = MCP URL> ─▶ MCP server
                                   token → org_id → tenant DB → User → service layer
```

* **MCP server = OAuth resource server only.** Auth0 stays the one IdP. We do not issue tokens.
* Separate ASGI process (`backend/mcp_server_asgi.py`, port 8001), same image/codebase as the API.
  Stateless HTTP, so N replicas behind the ingress need no sticky sessions.
* Standalone `fastmcp` (pinned `fastmcp==4.1.8`, which pulls `mcp==2.3.0`). Auth is a fastmcp
  `RemoteAuthProvider` wrapping our `Auth0TokenVerifier`; the HTTP app comes from `FastMCP.http_app()`.
  The MCP process deliberately does **not** initialise OpenTelemetry for now.

## Version state & history

| Date | State | Why |
|---|---|---|
| 2026-11-10 | `mcp==1.30.0`; OTel `1.21.0` / instrumentation `0.42b0`; `python-dotenv==1.0.0` | `mcp` 1.30 installed with all existing pins. `mcp` 2.3.0 / `fastmcp` 4.1.7 need `opentelemetry-api>=1.28` (and fastmcp `python-dotenv>=1.1.0`). |
| 2026-11-11 | `fastmcp==4.1.8` (+ `mcp 2.3.0`); OTel api/sdk/exporters `1.45.2`; instrumentation `0.66b2`; `python-dotenv==1.2.4` | Changed from `mcp 1.30.0` / OTel `1.21.0` / instr. `0.42b0` / dotenv `1.0.0` to track the latest MCP spec and AI-provider support. Same OTel bump in `requirements-observability.txt`. |

Verification of the 2026-11-11 change: `pip check` clean; all 54 `apps/mcp_server` tests pass; the real HTTP app was
exercised (401 + `WWW-Authenticate`, RFC 9728 metadata, 421 bad Host, valid RS256 token reaches tool code, wrong
aud/iss/expired/HS256 → 401, missing scope → 403). **Not yet run:** the existing Django API / Celery / OTel span export
on the new OTel + dotenv + pydantic/starlette versions, and a real Auth0 / real tenant DB. Do that regression pass before
merging. The MCP process does not initialise OpenTelemetry for now.

Migration notes (mcp 1.30 → fastmcp 4): imports `fastmcp.FastMCP`, `fastmcp.exceptions.ToolError`,
`fastmcp.server.dependencies.get_access_token`, `fastmcp.server.auth.{AccessToken,TokenVerifier,RemoteAuthProvider}`;
`call_tool` returns `ToolResult` (`.structured_content`); tool objects expose `.parameters` / `annotations.read_only_hint`;
`resource_base_url` is scheme+host (fastmcp appends the MCP path); host/origin protection must be enabled explicitly
(`host_origin_protection=True`, it is off by default).

## Non-negotiable rules

1. **Respect existing authorization and entity visibility.** Tools run through
   `runtime.run_as_user` and must call the same service layer / permission + location filters as
   the REST views. Never query models directly to "get the data faster".
2. **No token passthrough.** The MCP token is only valid for the MCP API (`aud` = `MCP_RESOURCE_URL`,
   a *dedicated* Auth0 API). Never forward it to the REST API or other services.
3. RS256 Auth0 tokens only. The backend's HS256 extended tokens are rejected (tested).
4. Read-only tools first. Write tools need their own scope, `destructiveHint` set honestly, and an
   audit-log entry.

## Opaque references (no raw UUIDs for the AI)

Ids are needed so the AI can chain calls (find an option -> filter by it, search -> `get_asset`, "assets created by me" ->
filter by the user's own id) but the model should never see or show them. `apps/mcp_server/refs.py`:

* Every UUID in every tool result becomes `ref_<43 chars>` - done centrally in `runtime.run_as_user`, so a new tool cannot forget.
* Tools decode references in their arguments (`decode_refs`) before calling the API; the API only ever sees real ids.
  A raw UUID typed by a human still works.
* Stateless: the reference is the id encrypted with AES-SIV (key = HKDF of `SECRET_KEY`), authenticated and bound to the
  token's `sub` + `org_id`. Same id -> same reference for the same user (comparable), unusable by anyone else, no shared
  store, works on N replicas. Rotating `SECRET_KEY` invalidates outstanding references (they only live for a conversation).
* **Switch: `MCP_MASK_IDS`** (env, default `true`). `false` = no masking: raw UUIDs are returned and accepted, the
  server instructions say "internal identifiers" instead of `ref_...`, and the tool descriptions (which are neutral:
  "opaque id") still tell the AI never to show ids to the user. Same code path, nothing else changes.
* Not an authorization mechanism: what a user may see/do is still decided by the API views.
* The server instructions and each id-returning tool description tell the AI to pass references back unchanged and never
  show them to the user (soft control; the encoding is the hard one).

## Identity tools

| Tool | Purpose |
|---|---|
| `ping` | Health check. |
| `whoami(include?, can?)` | The signed-in user, their role(s) and permissions. The AI picks what it needs: `include` = any of `profile` / `roles` / `permissions` (omitted = all, `[]` = none); `can` = yes/no checks like `["delete:asset"]` (max 20). The tool description carries usage guidance and worked examples for the AI. Profile + roles come from the real `users/me/` view (allow-listed fields only); permissions come from the same `apps.core.context` snapshot the REST permission classes use, and `can` calls `user.has_permission`. Always includes the granted OAuth scopes. Does not list location/category/status visibility (the asset tools enforce that). |

## Asset tools

| Tool | Purpose |
|---|---|
| `get_asset_search_schema` | Every filter (exact param names + operators) and sortable field the Asset Listing supports, **including this tenant's custom-form fields**. Built from the same table schema the list view uses (`/api/v1/table-config/asset/schema/`). |
| `find_filter_options(filter, search)` | Ids for reference filters (status, category, location, custom choice fields). Calls the dropdown view named in the schema (role-filtered like the UI). |
| `search_assets(filters, sort, output, limit, page)` | The Asset Listing in `cf=true` mode: filters + sort + paging, with a choice of output size (below). |
| `get_asset(asset_id, output)` | One asset incl. custom field values; `output` = `standard` (compact) or `full`. |

`search_assets` is the **standard list view, unmodified** (`AssetListCreateView`, `cf=true`), so permissions, role
filters, the disposed filter, runtime filters and custom-field filter/sort are the API's own. The table schema is used
for **filtering and sorting only** (grid display settings are ignored). MCP adds only: an allow-list of filter names /
sort keys from that schema (the AI cannot send `paginate`, `limit`, `cf`...), URL encoding of values, and size caps.
Values are validated by the API; where the API is lenient or inconsistent (e.g. invalid custom-field values are
ignored, free-text `search` is dropped in `cf=true` mode) MCP does **not** compensate - see [FOLLOWUP.md](FOLLOWUP.md),
which explains each issue, how to reproduce it and the suggested API fix.

**Choosing the serializer (`output`) to save tokens.** The list view already switches serializer from `?dropdown=true`
and the `requesting-client`/`view` headers; `output` selects one of those existing paths from a fixed table
(`asset_search.OUTPUT_LEVELS`, cheapest first):

| `output` | Serializer the view uses | Fields |
|---|---|---|
| `minimal` | `AssetMobileDropdownSerializer` | id, name |
| `brief` | `AssetWebDropdownSerializer` | id, asset_tag, asset_name (+ `name` = tag) |
| `summary` | `AssetMobileListSerializer` | id, tag, name, category, status, assigned_to, parent, location, department (plain text) |
| `standard` (default) | `AssetListSerializer`, compacted by MCP | id, tag, name, serial, rfid, values, status/category/location/department labels, custom fields |
| `full` | `AssetListSerializer`, untouched | ~40 fields with nested objects - large |

Custom-field values come only with `standard`/`full`. The AI cannot set headers or `dropdown` itself. Caveats (the mapping
leans on mobile/dropdown contracts; no light detail serializer) are in [FOLLOWUP.md](FOLLOWUP.md) B6.

There is no free-text parameter: to find text use text filters, e.g. `{"asset_name__icontains": "laptop"}`.
Filters are AND-ed.

## Transfer and disposal tools

Same four-tool shape as the asset tools, once per entity, generated from one template in
[tools/lifecycle.py](tools/lifecycle.py). Enabled with the asset tools (`MCP_ENABLE_ASSET_TOOLS`).

| Tool | Purpose |
|---|---|
| `get_transfer_search_schema` / `get_disposal_search_schema` | Filters and sortable fields from the `asset_transfer` / `asset_disposal` table schema (incl. custom fields). |
| `find_transfer_filter_options(filter, search)` / `find_disposal_filter_options(...)` | Ids for reference filters; same lookup as `find_filter_options`. |
| `search_transfers(filters, sort, output, limit, page)` / `search_disposals(...)` | `AssetTransferListView` / `AssetDisposalListView` in `cf=true` mode. **One row per asset line** of a request; rows of one request share `transfer_id` / `disposal_id`. `total` counts rows, not requests. `output` = `summary` / `standard` / `full`. |
| `get_transfer(request_id, output)` / `get_disposal(request_id, output)` | One whole request with all its assets via the request viewset `retrieve`; `request_id` is the `transfer_id` / `disposal_id` from search. `output` = `standard` / `full`. |

Visibility is the views' own (`HasAssetTransferPermission` / `HasAssetDisposalPermission`, `RoleTransferAccessFilterBackend` /
`RoleDisposalAccessFilterBackend`). Asset columns are filtered with an `asset__` prefix (e.g. `asset__asset_tag__icontains`).
These list views have a single serializer, so `summary` is MCP-side trimming of the standard row (smaller output, same
API work), unlike the asset `summary`, which switches serializer.

## Metric tools

Live, dashboard-style aggregates without a dashboard. Enabled with the asset tools (`MCP_ENABLE_ASSET_TOOLS`); no
per-tool OAuth scope, access is the user's own entitlement and visibility. Code: [tools/metrics.py](tools/metrics.py).

| Tool | Purpose |
|---|---|
| `get_metric_schema(source?)` | Sources (asset, transfer, disposal, audit, workflow, activity), their metrics, group-bys (incl. this tenant's `cf_<slug>` custom fields) and date-grouping support. With `source`, also the `filter_catalog` (exact filter params, operators, how to look up values). Wraps `GET /api/v1/dashboard/chart-schema/` through `call_view`. |
| `find_metric_filter_options(source, filter, search?, limit?)` | Ids for a reference filter of a metric source (location, status, custom choice fields...); same lookup as `find_filter_options`, against the metric source's own filter table. |
| `query_metric(source, metric, group_by, filters?, date_grouping?, sort?, top_n?)` | One aggregate, e.g. assets by location or transfer cost by month. Returns `labels`, `datasets`, `meta{total,truncated}` and what was `applied`. |

How it differs from the dashboard: nothing is stored. `query_metric` builds the widget config from its arguments and
sends it to the stateless `WidgetPreviewView` ([apps/dashboard/views.py](../dashboard/views.py)), which validates it with the same rules as saving a widget (`WidgetPreviewSerializer`, shared validators in
`services/widget_query.py`) and computes it with the same `ChartDataEngine`, so role scoping is the engine's own.
`rest_bridge.call_view` gained a `body=` argument for this JSON POST (read-only, same auth and error mapping).

**The preview view is MCP only, for web users it does not exist.** It is deliberately not routed in
`apps/dashboard/urls.py` (the bridge calls it in-process, so there is no URL), and it carries the `IsMcpRequest`
permission (`apps/dashboard/permissions.py`), which answers 403 to anything that lacks the Python-side
`request.is_mcp_request` flag set by `rest_bridge.call_view` (a header, cookie, query param or body field cannot set it).

The tool is generic: source, metric and group-by names are allow-listed from the live chart schema, so a new source or
metric in `apps/dashboard` needs no change here.

**Filters = table-config params** (`{filter_key}__{operator}`, custom fields included), checked against the table
that matches what the engine counts, and sent as `table_filters`:

| Source | Table (registry name) | Rows | How it is filtered |
|---|---|---|---|
| asset | `asset` (same as `search_assets`) | one per asset | the asset list view (`filter_queryset`: role backends + runtime filters) |
| transfer | `asset_transfer_request` ([configs/transfer_request.py](../table_config/configs/transfer_request.py)) | one per **request** | runtime + custom-field backends directly on `AssetTransferRequest` |
| disposal | `asset_disposal_request` ([configs/disposal_request.py](../table_config/configs/disposal_request.py)) | one per **request** | runtime + custom-field backends directly on `AssetDisposalRequest` |

The existing `asset_transfer` / `asset_disposal` tables (used by `search_transfers` / `search_disposals`) are one row per
asset line, so filters on them would have to be mapped back to request ids. The two request-level tables avoid that:
request columns are plain (`status`, `to_location`, `created_at`, ...) and the asset lines are an O2M sub-model
(`details__asset`, `details__from_location`, `details__sold_value`, ...), so a request counts when any line matches
(the runtime backend adds `.distinct()`). Request custom fields come natively (the models carry `CustomFieldModelMixin`).
`apps/dashboard/services/table_filters.py` turns the filtered rows into a primary-key subquery and the engine applies it
through `widget.restrict_to` on top of its own role scoping (the engine already scopes the request models). Invalid
custom-field values are rejected, not ignored (FOLLOWUP A1). The tables are not bound to any list view or web screen.

**MCP only.** Because the whole preview view is MCP only (above), so are `table_filters`. Saved widgets and the web
dashboard never set `restrict_to`, so they are unchanged. Audit, workflow and activity
have no table schema, so they accept no filters yet ([FOLLOWUP.md](FOLLOWUP.md) F2). Those sources are also not
role-scoped by the engine, see F1.

## Per-call guards (every tool)

`runtime.run_as_user(fn, tool=..., require_scopes=(...), audit_args={...})` is the single choke point:
scope check → rate limit → tenant/user resolution → tool body → **always** one audit record.
A new tool gets all of this by using it; there is no way to forget. Audit records never contain tokens
or raw arguments (SHA-256 prefix only). Outcomes: `ok`, `denied_scope`, `rate_limited`, `unlinked`,
`mcp_disabled` (tenant flag off), `tool_error` (deliberate, client-safe message), `error` (unexpected; client
sees only a reference id).

## Per-tenant enable flag (`mcp_enabled`) — Under Development

MCP is switched on **per tenant** from the admin portal (Organization create/edit → *Feature Configuration* →
**Enable MCP**, shown with an "Under Development" chip, next to *User Creation Mode*).

- Stored in `ClientOrganization.feature_flags["mcp_enabled"]` (boolean; no migration — it is a JSON key).
  Schema: `FeatureFlagService.MCP_ENABLED_FIELD` (`apps/multi_tenancy/service.py`); constant `MCP_ENABLED_FLAG`
  (`enums.py`); check `helper.is_mcp_enabled(client_org)`.
- **Default: disabled.** Fails closed: a missing key (existing orgs), `null` or any non-boolean means OFF; only a
  literal `true` enables it.
- Enforced in `runtime._run_sync`, i.e. for every tool call, right after the organization is resolved and
  **before** any tenant-DB work. The flag is read fresh on each call, so un-checking it takes effect immediately
  (no token/cache expiry to wait for). A refused call returns "MCP access is not enabled for your organization"
  and is audited as `mcp_disabled`.
- Not enforced: the unauthenticated `/health` route (carries no tenant data) and the bearer-token check itself
  (token validation happens before the tenant is known).
- Tests: `tests/test_feature_flag.py`.

## Health check

`GET /health` -> `200 {"status":"ok"}`. Public (no token) because kubelet probes and uptime monitors cannot do OAuth or
speak MCP. **Liveness only**: it proves the MCP process is up and serving; it does not touch the DB, Redis or Auth0 (so a
slow dependency can never trigger pod restarts) and returns no data. `/mcp` stays fully authenticated; the `ping` tool is
the authenticated "can my client reach the server" check.

DNS-rebinding protection (`MCP_ALLOWED_HOSTS`) applies to `/health` too. A kubelet probe sends the pod IP as `Host`, which
would get `421`, so configure the probe with a fixed header, e.g.
`httpGet: {path: /health, port: 8001, httpHeaders: [{name: Host, value: localhost:8001}]}` (`localhost:*` is allowed by
default), or add the probe host to `MCP_ALLOWED_HOSTS`. Verify the exact probe settings in the AKS manifests.

## Run locally

```bash
docker compose up mcp                      # or: cd backend && uvicorn mcp_server_asgi:application --port 8001
pytest backend/apps/mcp_server/tests -q    # smoke tests (no DB/network)
npx @modelcontextprotocol/inspector        # connect to http://localhost:8001/mcp
```

Needs env: `AUTH0_DOMAIN`, `MCP_RESOURCE_URL` (see `.env.example.azure`).

Connecting Claude Desktop to the local Docker server: see [CLAUDE_DESKTOP_LOCAL.md](CLAUDE_DESKTOP_LOCAL.md).

## One-time Auth0 setup (manual, per tenant)

1. Create the API: `python scripts/mcp/register_mcp_clients.py create-api --apply`
   (identifier = `MCP_RESOURCE_URL`; no scopes - access is decided by the user's internal AMS permissions).
2. Dashboard → Settings → Advanced: enable **Resource Parameter Compatibility Profile**
   (MCP clients send RFC 8707 `resource`; Auth0 natively expects `audience`).
   Verify with a real Claude connection.
3. Register one client per AI provider: `create-client --provider claude|chatgpt|copilot`.
   ChatGPT / Copilot callback URLs come from their connector UI — pass `--callback-url`.
4. Give users access: org login must be used so tokens carry `org_id` (tenant resolution).

In each AI product, add a custom connector with the MCP URL and enter the client id/secret
(Claude: *Advanced settings*; Copilot Studio: *OAuth 2.0 → Manual*; ChatGPT: connector auth settings).

## Open items / roadmap

- [x] Asset tools (`search_assets`, `get_asset`) call the real REST views via `rest_bridge.call_view`, so
      `HasAssetPermission` + role location/category/status/department filters + disposed filter apply unchanged.
      Covered by unit tests with a stand-in view only.
- [ ] **Verify against a real tenant DB** (`runtime._run_sync` + both asset tools): a restricted-role user must
      see fewer assets than an admin, and `get_asset` on a hidden asset must return "Not found".
- [ ] Check `*_detail` shapes in `tools/assets.py::_shape` against real serializer output.
- [ ] **Verify asset search on a real tenant** (only unit-tested with the view stubbed) - checklist in FOLLOWUP.md section D.
- [ ] Review FOLLOWUP.md and raise the API tickets (A1-A3, B1-B4).
- [x] Guards in `runtime.run_as_user` (`guard.py`): per-tool scope check, rate limit per (org, user)
      (`MCP_RATE_LIMIT_PER_MINUTE`, default 60, Redis cache, fails open), one audit log record per call on
      logger `apps.mcp_server.audit` (tool, outcome, duration, user, org, client, args *hash*), and sanitised
      unexpected errors (client gets a reference id; details only in server logs).
- [ ] Decide: should audit also be persisted in a tenant-DB table (needs a migration you generate manually)?
- [ ] Add Loki/Grafana alert on `mcp_outcome` in (`denied_scope`, `rate_limited`, `error`) spikes.
- [ ] Ingress/host `mcp.<domain>`, k8s manifests, CI build job (reuse backend image) — Infrastructure/IaC.
- [ ] Confirm DCR/CIMD stance per vendor (manual registration currently assumed everywhere).
- [ ] Phase 2: on-prem Authentik verifier (`AuthentikTokenVerifier`, same `TokenVerifier` protocol).
- [ ] Phase 2: OTel upgrade → mcp 2.x / OTel tracing on the MCP process.
