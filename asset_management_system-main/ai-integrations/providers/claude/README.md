# Claude plugin (initial draft)

A Claude Code / Cowork plugin that bundles the Asset Vision connector, the three agents and the asset-search skill.

```
.claude-plugin/plugin.json   manifest (hand-written)
.mcp.json                    the Asset Vision MCP server; URL from env ASSET_VISION_MCP_URL (hand-written)
agents/*.md                  GENERATED from ../../agents/
skills/<name>/SKILL.md       GENERATED from ../../skills/
```

Regenerate after editing a source: `python ai-integrations/build.py` (`--check` in CI).

## Try it locally

```powershell
$env:ASSET_VISION_MCP_URL = "http://localhost:8001/mcp"   # dev only; see [CLAUDE_DESKTOP_LOCAL.md](../../../backend/apps/mcp_server/CLAUDE_DESKTOP_LOCAL.md) for the server side
claude --plugin-dir ai-integrations/providers/claude
```

Then run `/mcp` to sign in through Auth0, and `/agents` to confirm the three agents are listed.

## Not verified yet

- **OAuth from `.mcp.json`.** Auth0 clients are pre-registered manually (no DCR), so the client id/secret must be supplied
  per user or per client. Check how the current Claude Code plugin/MCP config accepts a static OAuth client; none is
  put in this file. Never commit client secrets.
- **Tool names.** Plugin-provided MCP tools may be namespaced differently from `mcp__asset-vision__<tool>`. The agents do not
  restrict `tools:` for that reason. Once confirmed, add an allow-list so the agents are limited to Asset Vision tools.
- **Plugin install** from a marketplace / Cowork org distribution is not set up.
- The Financial agent has almost no usable tools until Tier A in
  [AGENT_TOOLS_PLAN.md](../../../backend/apps/mcp_server/AGENT_TOOLS_PLAN.md) is built (depreciation / NBV). The Executive
  agent can answer figure questions with `query_metric`; its dashboard-summary, coverage and depreciation tools are still
  planned. Their prompts say so.
