# AI provider integrations

Everything a specific AI product needs on top of the MCP server (plugins, skills, agent prompts), kept apart from the
server code. The server itself stays provider-neutral.

```
ai-integrations/
  agents/        SOURCE  provider-neutral agent definitions (prompt + tool lists)
  skills/        SOURCE  provider-neutral how-to-use-the-tools knowledge
  build.py       renders the provider packages from the sources (stdlib only; --check for CI)
  providers/
    claude/      initial draft: plugin manifest, .mcp.json, generated agents + skill
    openai/      stub
    copilot/     stub
    gemini/      stub
```

## Rules
- Edit only `agents/` and `skills/` for content. Files under `providers/*/agents|skills` are generated.
- A provider folder owns only what is provider-specific (manifest, connector config, format).
- Agent files list `tools` (exist now) and `planned_tools` (do not exist). Move a tool across when it ships; the
  tool list must match `backend/apps/mcp_server/tools/*.py` and [AGENT_TOOLS_PLAN.md](../backend/apps/mcp_server/AGENT_TOOLS_PLAN.md).
- This folder is updated in the same change as any MCP tool change (see rule 11 in `.claude/rules/mcp-server.md`):
  sources, then `python ai-integrations/build.py`, then `--check` must pass.
- Agents add no authorization of their own: the tools return what the user may see, and prompts must not invite
  workarounds. No secrets or client ids in this tree.
- Architecture, security and compliance decisions are for people; prompts say so.

## Add a provider
1. Register its Auth0 client (`backend/scripts/mcp/register_mcp_clients.py`).
2. Create `providers/<name>/` with a README and the connector config.
3. Add a renderer to `build.py` if it consumes agent/skill text.
