# Microsoft Copilot (stub, not implemented)

Planned: Copilot Studio connector (OAuth 2.0 -> Manual; client from `register_mcp_clients.py --provider copilot`) and a
Copilot Studio agent whose instructions are rendered from `../../agents/*.md`.

To implement:
1. Confirm current Copilot Studio MCP connector requirements (callback URL, instruction length limits).
2. Add a renderer to `../../build.py` that writes instructions into this folder.
3. Document the setup here; keep secrets out of the repo.
