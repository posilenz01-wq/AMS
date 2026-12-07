---
paths:
  - "backend/apps/mcp_server/**"
  - "ai-integrations/**"
  - "backend/mcp_server_asgi.py"
  - "backend/scripts/mcp/**"
---

# MCP server

Full design: `backend/apps/mcp_server/README.md`. Cloud/Auth0 first; Authentik later.

1. **Respect existing authorization and entity visibility.** Tools run via `runtime.run_as_user` and call the
   same service layer / permission / location filters as REST views. No direct ORM shortcuts.
   Mechanism: `rest_bridge.call_view` drives the real DRF view (permission_classes + filter_backends) with the
   user force-authenticated. Pick output fields from the serializer payload; never add fields it didn't return.
2. MCP is an OAuth **resource server only**. Auth0 issues tokens. Token `aud` = `MCP_RESOURCE_URL`
   (dedicated Auth0 API, not `AUTH0_API_IDENTIFIER`). **No token passthrough** to other services.
3. RS256 Auth0 only; HS256 backend tokens rejected. Fail closed (return None → 401).
4. Tools: read-only first; honest `ToolAnnotations`; scope-gated; bounded output (`limit` ≤ 50);
   descriptions are LLM prompts.
5. SDK: standalone `fastmcp` (pinned `fastmcp==4.1.8`, brings `mcp 2.3.0`; needs OTel ≥ 1.28 — backend now pins
   1.45.2 / instr. 0.66b2, dotenv 1.2.4). Imports come from `fastmcp.*`, not `mcp.server.fastmcp`. Version state +
   history are in the README "Version state & history" table and the comment above `fastmcp==` in
   requirements.txt — when versions change, update both. MCP process does not init OTel for now.
6. Client registration is manual: `backend/scripts/mcp/register_mcp_clients.py` (dry-run by default).
7. Every tool body runs through `runtime.run_as_user(fn, tool=..., require_scopes=..., audit_args=...)` —
   that gives scope check, rate limit and the audit record. Never call tenant/DB code outside it, never log
   raw args or tokens, never return `str(exception)` to the client.
8. Search/list tools use the standard list view + its table schema (filter/sort only). MCP adds NO workarounds for API
   bugs: filter names/sort keys are allow-listed from the schema, values are encoded not validated (the API validates).
   API gaps go in `backend/apps/mcp_server/FOLLOWUP.md` (what/where/how to reproduce/fix), not into MCP code. Option
   lookups use datasource paths from OUR schema only. New list-style tools follow the same pattern.
9. Any tool/auth change needs a test in `apps/mcp_server/tests/`.
10. **The AI never sees raw UUIDs** (`apps/mcp_server/refs.py`). `runtime.run_as_user` replaces every UUID in every
    tool result with an opaque `ref_...` (stateless AES-SIV, bound to token `sub` + `org_id`) - automatic, don't
    re-implement. Tool ARGUMENTS that can carry ids must go through `decode_refs(...)` before use (filters,
    `*_id` params); raw UUIDs still pass through. A reference is not authorization - visibility stays with the API.
    Switchable with env `MCP_MASK_IDS` (default true; false = raw ids, helpers become no-ops - keep tool code
    mode-agnostic, always call the helpers). Tool descriptions say: pass ids back unchanged, never show them to the user. New tools that take ids: call
    `decode_refs` and add a test (see `tests/test_refs.py`).
11. **Keep `ai-integrations/` in sync - in the same change, every time.** Adding, renaming, removing or changing the
    behaviour/arguments of an MCP tool (or its `output` levels, id rules, filters) means also updating:
    - `ai-integrations/agents/*.md`: the `tools` / `planned_tools` lists (move a tool across when it ships) and any
      prompt text that describes the tool;
    - `ai-integrations/skills/*.md`: the how-to for that tool (add a new skill for a new tool family);
    - then run `python ai-integrations/build.py` (regenerates `providers/claude/**`; never hand-edit generated files)
      and `python ai-integrations/build.py --check` must pass;
    - the tool tables in `backend/apps/mcp_server/README.md` and "What already exists" in `AGENT_TOOLS_PLAN.md`.
    Edit the neutral sources only, never put provider files under `backend/`, and mention in the summary which
    `ai-integrations` files changed (or why none needed to).

<!-- TODO(Balaji): audit-log format for tool calls, per-tenant rate limits, write-tool approval policy -->
