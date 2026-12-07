# OpenAI / ChatGPT (stub, not implemented)

Planned: ChatGPT custom connector (MCP URL + Auth0 client from `register_mcp_clients.py --provider chatgpt`) and,
if wanted, an OpenAI Agents SDK / Custom GPT definition rendered from `../../agents/*.md`.

To implement:
1. Confirm current OpenAI MCP connector requirements (auth flow, callback URL, tool-name constraints).
2. Add a renderer to `../../build.py` that writes the agent prompts in OpenAI's format into this folder.
3. Document the connector setup here; keep secrets out of the repo.
